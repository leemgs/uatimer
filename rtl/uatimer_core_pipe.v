/*
 * uatimer_core_pipe.v - pipelined variant of rtl/uatimer_core.v that closes
 * 48 MHz on the iCE40 HX8K timing model.
 *
 * The base core (rtl/uatimer_core.v) accumulates the whole post-multiplier
 * chain - two rounding adds, the T_max clamp, the floor clamp and the 32-bit
 * deadline add - in one combinational path feeding S_FIN (189 logic levels,
 * Fmax 38.55-40.46 MHz).  This variant registers the threshold computation
 * in three pipeline stages:
 *
 *   S_FIN0 : register scaled_ms  from prod_scaled (rounding adds + T_max clip)
 *   S_FIN1 : register t_eff_r    (floor clamp + T_max clip)
 *   S_FIN2 : register deadline_ms from t_last + t_eff_r and pulse done
 *
 * All arithmetic, rounding, saturation, floors, amortisation and inhibit
 * semantics are identical to the base core; only the latency grows by two
 * cycles (event path 79 -> 81 cycles, mode change <= 22 -> <= 24 cycles).
 * Bit-identity to rtl/uatimer_fixed_ref.c is checked by
 * rtl/tb_uatimer_core_pipe.v.
 *
 * SPDX-License-Identifier: Apache-2.0
 */
module uatimer_core_pipe #(
    parameter integer LAMBDA_Q = 32768,   // 0.5  in Q0.16
    parameter integer T_HAT0_MS = 1000,
    parameter integer T_BE_MS = 226,
    parameter integer T_MAX_MS = 30000,
    parameter integer T_MIN_MS0 = 50,     // configured mode floors: energy, balanced, latency, duty
    parameter integer T_MIN_MS1 = 50,
    parameter integer T_MIN_MS2 = 100,
    parameter integer T_MIN_MS3 = 226,
    parameter integer RHO_Q0 = 45875,     // 0.7  in Q0.16 (energy-conservative)
    parameter integer RHO_Q1 = 65536,     // 1.0           (balanced)
    parameter integer RHO_Q2 = 85197,     // 1.3           (latency-critical)
    parameter integer RHO_Q3 = 0,         // 0             (duty-cycled)
    parameter integer AMORT_K = 3,
    parameter integer TOL_Q = 6554,       // 0.1  in Q0.16
    parameter integer INHIBIT_LATENCY = 1
)(
    input  wire        clk,
    input  wire        rst_n,
    input  wire        cmd_valid,
    input  wire        cmd,          // 0 = event(now_ms), 1 = set_mode(cmd_mode)
    input  wire [31:0] now_ms,
    input  wire [1:0]  cmd_mode,
    output reg         done,
    output reg  [19:0] t_eff_ms,
    output reg  [31:0] deadline_ms,
    output reg         armed,
    output reg  [1:0]  mode_out,
    output reg  [31:0] hat_q_out,
    output reg  [7:0]  n_stable_out,
    output reg         busy
);

    // ---------------- constant views of the parameters ----------------
    localparam [19:0] T_BE_20   = T_BE_MS;
    localparam [19:0] T_MAX_20  = T_MAX_MS;
    localparam [16:0] LAMBDA_17 = LAMBDA_Q;
    localparam [16:0] ONEML_17  = 17'd65536 - LAMBDA_Q[16:0];
    localparam [16:0] TOL_17    = TOL_Q;
    localparam [16:0] ONEMT_17  = 17'd65536 - TOL_Q[16:0];

    // ---------------- FSM state encoding ----------------
    localparam [4:0]
        S_IDLE     = 5'd0,
        S_M1       = 5'd1,   // periodicity: TOL_Q * t_ref
        S_M1W      = 5'd2,
        S_M2       = 5'd3,   // EWMA: LAMBDA_Q * hat
        S_M2W      = 5'd4,
        S_M3       = 5'd5,   // EWMA: (65536-LAMBDA_Q) * idle_q
        S_M3W      = 5'd6,
        S_TH0      = 5'd7,   // choose floor; duty amortisation test
        S_AM       = 5'd8,   // (65536-TOL_Q) * t_ref
        S_AMW      = 5'd9,
        S_M4       = 5'd10,  // mode scale: rho_q * hat
        S_M4W      = 5'd11,
        S_FIN0     = 5'd12,  // pipeline: register scaled_ms
        S_FIN1     = 5'd13,  // pipeline: register clamped threshold
        S_FIN2     = 5'd14;  // pipeline: register deadline and outputs

    reg [4:0] state;

    // ---------------- architectural state ----------------
    reg [31:0] hat_q;
    reg [31:0] t_last;
    reg [31:0] t_ref;
    reg [7:0]  n_stable;
    reg [1:0]  mode;

    // ---------------- working registers ----------------
    reg [31:0] idle_reg;
    reg [31:0] dev_reg;
    reg        tref_pos;
    reg [48:0] partial;
    reg [48:0] prod_scaled;
    reg [19:0] floor_ms;
    reg [31:0] idle_q_reg;
    reg [19:0] scaled_r;   // pipeline stage 0: scaled threshold (ms)
    reg [19:0] te_r;       // pipeline stage 1: clamped threshold (ms)

    // ---------------- shared sequential multiplier ----------------
    reg        mul_busy;
    reg        mul_ready;
    reg [48:0] mul_mcand;
    reg [16:0] mul_mplier;
    reg [48:0] mul_acc;
    reg [4:0]  mul_cnt;

    function [16:0] rho_of;
        input [1:0] m;
        begin
            case (m)
                2'd0: rho_of = RHO_Q0[16:0];
                2'd1: rho_of = RHO_Q1[16:0];
                2'd2: rho_of = RHO_Q2[16:0];
                default: rho_of = RHO_Q3[16:0];
            endcase
        end
    endfunction

    function [19:0] hard_floor;
        input [1:0] m;
        reg [19:0] cfg_min;
        begin
            case (m)
                2'd0: cfg_min = T_MIN_MS0[19:0];
                2'd1: cfg_min = T_MIN_MS1[19:0];
                2'd2: cfg_min = T_MIN_MS2[19:0];
                default: cfg_min = T_MIN_MS3[19:0];
            endcase
            hard_floor = (cfg_min > T_BE_20) ? cfg_min : T_BE_20;
        end
    endfunction

    // ---- stage 0 combinational: rounding and T_max clip off prod_scaled ----
    wire [48:0] scaled_q12      = (prod_scaled + 49'd32768) >> 16;
    wire [48:0] scaled_int_wide = (scaled_q12 + 49'd2048) >> 12;
    wire [19:0] scaled_ms       = (scaled_int_wide >= {29'd0, T_MAX_20}) ? T_MAX_20
                                                                          : scaled_int_wide[19:0];

    // ---- stage 1 combinational: floor clamp off registered scaled_r ----
    wire [19:0] fl_c            = (floor_ms > T_MAX_20) ? T_MAX_20 : floor_ms;
    wire [19:0] te_c            = (scaled_r < fl_c) ? fl_c : scaled_r;
    wire [19:0] te_f            = (te_c > T_MAX_20) ? T_MAX_20 : te_c;

    // ---- stage 2 combinational: deadline off registered te_r ----
    wire [32:0] dl_sum          = {1'b0, t_last} + {13'd0, te_r};
    wire [32:0] dl_c            = dl_sum[32] ? 33'h0_FFFF_FFFF : {1'b0, dl_sum[31:0]};

    // ---- EWMA sum saturation (49-bit sum >> 16 may exceed 32 bits) ----
    wire [48:0] ewma_sum   = partial + mul_acc + 49'd32768;
    wire [48:0] ewma_shift = ewma_sum >> 16;
    wire [31:0] hat_new    = (ewma_shift > 49'h0_FFFF_FFFF) ? 32'hFFFF_FFFF : ewma_shift[31:0];

    wire inhibit_cur = (mode == 2'd2) && (INHIBIT_LATENCY != 0);

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state        <= S_IDLE;
            hat_q        <= T_HAT0_MS << 12;
            t_last       <= 32'd0;
            t_ref        <= 32'd0;
            n_stable     <= 8'd0;
            mode         <= 2'd1;            // balanced after init, as ua_init
            t_eff_ms     <= 20'd0;
            deadline_ms  <= 32'd0;
            armed        <= 1'b0;
            mode_out     <= 2'd1;
            hat_q_out    <= T_HAT0_MS << 12;
            n_stable_out <= 8'd0;
            done         <= 1'b0;
            busy         <= 1'b0;
            mul_busy     <= 1'b0;
            mul_ready    <= 1'b0;
            mul_mcand    <= 49'd0;
            mul_mplier   <= 17'd0;
            mul_acc      <= 49'd0;
            mul_cnt      <= 5'd0;
            idle_reg     <= 32'd0;
            dev_reg      <= 32'd0;
            tref_pos     <= 1'b0;
            partial      <= 49'd0;
            prod_scaled  <= 49'd0;
            floor_ms     <= 20'd0;
            idle_q_reg   <= 32'd0;
            scaled_r     <= 20'd0;
            te_r         <= 20'd0;
        end else begin
            done <= 1'b0;

            // ---- shared sequential 32x17 multiplier: 17 shift-add cycles ----
            if (mul_busy) begin
                if (mul_mplier[0]) mul_acc <= mul_acc + mul_mcand;
                mul_mcand  <= mul_mcand << 1;
                mul_mplier <= {1'b0, mul_mplier[16:1]};
                if (mul_cnt == 5'd1) begin
                    mul_busy  <= 1'b0;
                    mul_cnt   <= 5'd0;
                    mul_ready <= 1'b1;
                end else begin
                    mul_cnt <= mul_cnt - 5'd1;
                end
            end

            case (state)
                S_IDLE: begin
                    busy <= 1'b0;
                    if (cmd_valid) begin
                        busy <= 1'b1;
                        if (cmd == 1'b1) begin
                            mode  <= cmd_mode;
                            state <= S_TH0;
                        end else begin
                            if (now_ms > t_last) begin
                                idle_reg   <= now_ms - t_last;
                                dev_reg    <= (now_ms - t_last > t_ref) ? (now_ms - t_last - t_ref)
                                                                        : (t_ref - (now_ms - t_last));
                                idle_q_reg <= ((now_ms - t_last) >= 32'h0010_0000) ? 32'hFFFF_FFFF
                                              : ((now_ms - t_last) << 12);
                            end else begin
                                idle_reg   <= 32'd0;
                                dev_reg    <= t_ref;
                                idle_q_reg <= 32'd0;
                            end
                            tref_pos <= (t_ref != 32'd0);
                            t_last   <= now_ms;
                            state    <= S_M1;
                        end
                    end
                end

                // ---- periodicity test: TOL_Q * t_ref ----
                S_M1: begin
                    mul_mcand  <= {17'd0, t_ref};
                    mul_mplier <= TOL_17;
                    mul_acc    <= 49'd0;
                    mul_cnt    <= 5'd17;
                    mul_busy   <= 1'b1;
                    mul_ready  <= 1'b0;
                    state      <= S_M1W;
                end
                S_M1W: begin
                    if (mul_ready) begin
                        mul_ready <= 1'b0;
                        if (tref_pos && ({1'b0, dev_reg, 16'd0} <= mul_acc)) begin
                            if (n_stable != 8'hFF) n_stable <= n_stable + 8'd1;
                        end else begin
                            n_stable <= 8'd0;
                        end
                        t_ref <= idle_reg;
                        state <= S_M2;
                    end
                end

                // ---- EWMA: LAMBDA_Q * hat ----
                S_M2: begin
                    mul_mcand  <= {17'd0, hat_q};
                    mul_mplier <= LAMBDA_17;
                    mul_acc    <= 49'd0;
                    mul_cnt    <= 5'd17;
                    mul_busy   <= 1'b1;
                    mul_ready  <= 1'b0;
                    state      <= S_M2W;
                end
                S_M2W: begin
                    if (mul_ready) begin
                        mul_ready <= 1'b0;
                        partial <= mul_acc;
                        state   <= S_M3;
                    end
                end

                // ---- EWMA: (65536-LAMBDA_Q) * idle_q ----
                S_M3: begin
                    mul_mcand  <= {17'd0, idle_q_reg};
                    mul_mplier <= ONEML_17;
                    mul_acc    <= 49'd0;
                    mul_cnt    <= 5'd17;
                    mul_busy   <= 1'b1;
                    mul_ready  <= 1'b0;
                    state      <= S_M3W;
                end
                S_M3W: begin
                    if (mul_ready) begin
                        mul_ready <= 1'b0;
                        hat_q <= hat_new;
                        state <= S_TH0;
                    end
                end

                // ---- threshold: floor, optional amortisation test, scale ----
                S_TH0: begin
                    floor_ms <= hard_floor(mode);
                    if (mode == 2'd3 && AMORT_K != 0 && ({24'd0, n_stable} >= AMORT_K)) begin
                        state <= S_AM;
                    end else begin
                        state <= S_M4;
                    end
                end

                S_AM: begin
                    mul_mcand  <= {17'd0, t_ref};
                    mul_mplier <= ONEMT_17;
                    mul_acc    <= 49'd0;
                    mul_cnt    <= 5'd17;
                    mul_busy   <= 1'b1;
                    mul_ready  <= 1'b0;
                    state      <= S_AMW;
                end
                S_AMW: begin
                    if (mul_ready) begin
                        mul_ready <= 1'b0;
                        if (mul_acc >= ({29'd0, T_BE_20} << 16)) floor_ms <= 20'd0;
                        state <= S_M4;
                    end
                end

                // ---- mode scale: rho_q * hat ----
                S_M4: begin
                    mul_mcand  <= {17'd0, hat_q};
                    mul_mplier <= rho_of(mode);
                    mul_acc    <= 49'd0;
                    mul_cnt    <= 5'd17;
                    mul_busy   <= 1'b1;
                    mul_ready  <= 1'b0;
                    state      <= S_M4W;
                end
                S_M4W: begin
                    if (mul_ready) begin
                        mul_ready   <= 1'b0;
                        prod_scaled <= mul_acc;
                        state       <= S_FIN0;
                    end
                end

                // ---- pipeline stage 0: rounding + T_max clip ----
                S_FIN0: begin
                    scaled_r <= scaled_ms;
                    state    <= S_FIN1;
                end

                // ---- pipeline stage 1: floor clamp + T_max clip ----
                S_FIN1: begin
                    te_r  <= te_f;
                    state <= S_FIN2;
                end

                // ---- pipeline stage 2: deadline and outputs ----
                S_FIN2: begin
                    t_eff_ms     <= te_r;
                    deadline_ms  <= dl_c[31:0];
                    armed        <= !inhibit_cur;
                    mode_out     <= mode;
                    hat_q_out    <= hat_q;
                    n_stable_out <= n_stable;
                    done         <= 1'b1;
                    busy         <= 1'b0;
                    state        <= S_IDLE;
                end

                default: state <= S_IDLE;
            endcase
        end
    end

endmodule
