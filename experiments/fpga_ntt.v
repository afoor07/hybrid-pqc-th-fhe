// Ускоритель умножения полиномов в кольце Z_q[x]/(x^N+1)
// Реализация для FPGA: порты плоские (packed), внутри — unpacked arrays
// Это стандартный паттерн для синтеза (Vivado/Quartus)

module poly_multiplier #(
    parameter N = 16,    // Размер полинома (в демо уменьшили для быстрой симуляции)
    parameter W = 16     // Разрядность коэффициента
)(
    input  wire                  clk,
    input  wire                  rst,
    input  wire                  start,
    input  wire [N*W-1:0]        poly_a_flat,   // Плоская шина A
    input  wire [N*W-1:0]        poly_b_flat,   // Плоская шина B
    output reg  [N*W-1:0]        poly_res_flat, // Плоская шина результата
    output reg                   done
);

    // Внутренние unpacked-массивы (удобно для алгоритма)
    reg  [W-1:0] a [0:N-1];
    reg  [W-1:0] b [0:N-1];
    reg  [W-1:0] res [0:N-1];

    // Счётчики конвейера
    reg [5:0] state;
    reg [5:0] i, j;
    reg [2*W:0] acc;  // Аккумулятор (шире, чтобы не было переполнения)

    // Распаковка плоских шин во внутренние массивы
    integer k;
    always @(posedge clk) begin
        if (start && state == 0) begin
            for (k = 0; k < N; k = k + 1) begin
                a[k] <= poly_a_flat[k*W +: W];
                b[k] <= poly_b_flat[k*W +: W];
            end
        end
    end

    // Конечный автомат умножения (schoolbook, O(N^2))
    // В реальном проекте здесь был бы конвейеризованный NTT (O(N log N))
    always @(posedge clk) begin
        if (rst) begin
            state <= 0;
            i <= 0;
            j <= 0;
            done <= 0;
            for (k = 0; k < N; k = k + 1) res[k] <= 0;
        end
        else if (start) begin
            case (state)
                0: begin
                    // Инициализация
                    state <= 1;
                    i <= 0;
                    done <= 0;
                    for (k = 0; k < N; k = k + 1) res[k] <= 0;
                end

                1: begin
                    // Начало новой строки результата
                    if (i < N) begin
                        acc <= 0;
                        j <= 0;
                        state <= 2;
                    end else begin
                        state <= 4;  // Готово
                    end
                end

                2: begin
                    // Накопление: res[i] += a[j] * b[(i-j) mod N]
                    if (j < N) begin
                        acc <= acc + (a[j] * b[(i - j + N) % N]);
                        j <= j + 1;
                    end else begin
                        res[i] <= acc[W-1:0];  // Усечение до W бит
                        state <= 3;
                    end
                end

                3: begin
                    // Переход к следующему i
                    i <= i + 1;
                    state <= 1;
                end

                4: begin
                    // Упаковка результата в плоскую шину
                    for (k = 0; k < N; k = k + 1) begin
                        poly_res_flat[k*W +: W] <= res[k];
                    end
                    done <= 1;
                    state <= 5;
                end

                default: state <= 5;
            endcase
        end
    end
endmodule
