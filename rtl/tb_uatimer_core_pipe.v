/*
 * tb_uatimer_core_pipe.v - testbench for rtl/uatimer_core.v.
 *
 * Reads a command stream from +STIM=<file> (R reset, M <mode>, E <now_ms>),
 * drives the DUT, waits for `done` after every command and writes the
 * architectural outputs to +OUT=<file> in the same format as
 * rtl/uatimer_fixed_ref.c --twin, so the two files can be diffed bit for bit.
 *
 * SPDX-License-Identifier: Apache-2.0
 */
`timescale 1ns/1ps
module tb_uatimer_core_pipe;
    reg clk = 0;
    reg rst_n = 0;
    reg cmd_valid = 0;
    reg cmd = 0;
    reg [31:0] now_ms = 0;
    reg [1:0] cmd_mode = 0;
    wire done;
    wire [19:0] t_eff_ms;
    wire [31:0] deadline_ms;
    wire armed;
    wire [1:0] mode_out;
    wire [31:0] hat_q_out;
    wire [7:0] n_stable_out;
    wire busy;

    uatimer_core_pipe dut (
        .clk(clk), .rst_n(rst_n), .cmd_valid(cmd_valid), .cmd(cmd),
        .now_ms(now_ms), .cmd_mode(cmd_mode), .done(done),
        .t_eff_ms(t_eff_ms), .deadline_ms(deadline_ms), .armed(armed),
        .mode_out(mode_out), .hat_q_out(hat_q_out), .n_stable_out(n_stable_out),
        .busy(busy)
    );

    always #5 clk = ~clk;
    integer cyc = 0;
    integer c0;
    always @(posedge clk) cyc <= cyc + 1;

    integer fi, fo, rc, guard;
    reg [7:0] op;
    reg [31:0] nowv;
    reg [31:0] m;
    reg [1023:0] stim_path, out_path;

    task wait_done;
        begin : wd
            guard = 0;
            while (!done && guard < 100000) begin
                @(posedge clk);
                guard = guard + 1;
            end
            if (!done) begin
                $display("TIMEOUT waiting for done");
                $finish;
            end
        end
    endtask

    initial begin
        if (!$value$plusargs("STIM=%s", stim_path)) begin
            $display("missing +STIM"); $finish;
        end
        if (!$value$plusargs("OUT=%s", out_path)) begin
            $display("missing +OUT"); $finish;
        end
        fi = $fopen(stim_path, "r");
        fo = $fopen(out_path, "w");
        if (fi == 0 || fo == 0) begin
            $display("cannot open files"); $finish;
        end
        rst_n = 0;
        repeat (4) @(posedge clk);
        rst_n = 1;
        @(posedge clk);

        while (!$feof(fi)) begin
            rc = $fscanf(fi, " %c", op);
            if (rc != 1) begin
                // end of file or whitespace only
            end else if (op == "R") begin
                rst_n = 0;
                repeat (3) @(posedge clk);
                rst_n = 1;
                @(posedge clk);
            end else if (op == "M") begin
                rc = $fscanf(fi, "%d", m);
                cmd_valid = 1; cmd = 1; cmd_mode = m[1:0]; c0 = cyc;
                @(posedge clk);
                cmd_valid = 0;
                wait_done;
                $display("CYC M %0d", cyc - c0);
                $fwrite(fo, "M %0d %0d %0d %0d %0d %0d\n", t_eff_ms, deadline_ms, armed,
                        mode_out, hat_q_out, n_stable_out);
                @(posedge clk);
            end else if (op == "E") begin
                rc = $fscanf(fi, "%d", nowv);
                cmd_valid = 1; cmd = 0; now_ms = nowv; c0 = cyc;
                @(posedge clk);
                cmd_valid = 0;
                wait_done;
                $display("CYC E %0d", cyc - c0);
                $fwrite(fo, "E %0d %0d %0d %0d %0d %0d\n", t_eff_ms, deadline_ms, armed,
                        mode_out, hat_q_out, n_stable_out);
                @(posedge clk);
            end else begin
                // skip to end of line
                rc = $fgetc(fi);
            end
        end
        $fclose(fo);
        $fclose(fi);
        $display("TB_DONE");
        $finish;
    end
endmodule
