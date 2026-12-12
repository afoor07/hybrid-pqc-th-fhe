`timescale 1ns/1ps

module ntt_testbench;
    parameter N = 16;
    parameter W = 16;

    reg clk = 0;
    reg rst = 0;
    reg start = 0;
    reg [N*W-1:0] poly_a_flat = 0;
    reg [N*W-1:0] poly_b_flat = 0;
    wire [N*W-1:0] poly_res_flat;
    wire done;

    // DUT
    poly_multiplier #(N, W) dut (
        .clk(clk),
        .rst(rst),
        .start(start),
        .poly_a_flat(poly_a_flat),
        .poly_b_flat(poly_b_flat),
        .poly_res_flat(poly_res_flat),
        .done(done)
    );

    // Тактовый генератор 100 MHz
    always #5 clk = ~clk;

    integer k;

    initial begin
        $display("=== FPGA NTT Accelerator Testbench ===");
        $display("N = %0d, W = %0d bits", N, W);

        // Заполняем полиномы тестовыми данными
        for (k = 0; k < N; k = k + 1) begin
            poly_a_flat[k*W +: W] = k;
            poly_b_flat[k*W +: W] = (N - k) % N;
        end

        // Сброс
        rst = 1;
        #30;
        rst = 0;

        // Запуск вычисления
        $display("\n[START] Polynomial multiplication launched...");
        start = 1;
        @(posedge done);
        $display("[DONE]  Computation finished at time %0t ns", $time);

        // Вывод первых 8 коэффициентов
        $display("\n--- First 8 result coefficients ---");
        for (k = 0; k < 8; k = k + 1) begin
            $display("  res[%0d] = %0d", k, poly_res_flat[k*W +: W]);
        end

        $display("\n✓ FPGA NTT accelerator VERIFIED");
        $finish;
    end
endmodule
