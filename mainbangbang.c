#include <stdio.h>
#include "pico/stdlib.h"
#include "hardware/adc.h"
#include "hardware/pwm.h"

// Configuration
#define PWM_FREQ_HZ 100000  // PWM frequency in Hz (100kHz)
#define ADC_FILTER_ALPHA 0.1f  // Exponential filter (0.01=heavy, 0.1=light)

// Pin definitions
#define FEEDBACK_PIN 40     // GPIO40 = ADC0 - voltage divider from Vout
#define FEEDBACK_ADC_CH 0   // ADC channel 0
#define PWM_PIN 15          // PWM output pin

// PWM calculation constants (150MHz system clock on RP2350)
#define SYS_CLK_HZ 150000000
#define PWM_WRAP 1249       // 1250 counts for good resolution
#define PWM_CLKDIV ((float)SYS_CLK_HZ / (PWM_FREQ_HZ * (PWM_WRAP + 1)))

// Bang-bang control parameters
// Voltage divider: 33k + 10k = divide by 4.3
// At 9V output: 9V / 4.3 = 2.09V at ADC
// ADC value: 2.09V / 3.3V * 4096 = 2597
#define TARGET_ADC 2900     // Target ~9V output
#define HYSTERESIS 50       // ~0.2V hysteresis at output

// Safety limits
#define DUTY_MIN 0          // Minimum duty cycle
#define DUTY_MAX 1100       // Max ~88% - never go to 100% on boost converter!
#define DUTY_STEP 10       // How much to change per iteration

int main() {
    stdio_init_all();

    // Initialize ADC
    adc_init();
    adc_gpio_init(FEEDBACK_PIN);
    adc_select_input(FEEDBACK_ADC_CH);

    // Initialize PWM
    gpio_set_function(PWM_PIN, GPIO_FUNC_PWM);
    uint slice_num = pwm_gpio_to_slice_num(PWM_PIN);

    // Configure PWM frequency
    pwm_set_clkdiv(slice_num, PWM_CLKDIV);
    pwm_set_wrap(slice_num, PWM_WRAP);
    pwm_set_enabled(slice_num, true);

    uint16_t duty = 400;  // Start at 0% duty
    uint32_t loop_count = 0;
    float filtered_adc = adc_read();  // Initialize with first reading

    while (true) {
        uint16_t adc_raw = adc_read();
        filtered_adc = ADC_FILTER_ALPHA * adc_raw + (1.0f - ADC_FILTER_ALPHA) * filtered_adc;

        // Bang-bang control with hysteresis
        if (filtered_adc < TARGET_ADC - HYSTERESIS) {
            // Voltage too low - increase duty cycle
            if (duty < DUTY_MAX) {
                duty += DUTY_STEP;
            }
        } else if (filtered_adc > TARGET_ADC + HYSTERESIS) {
            // Voltage too high - decrease duty cycle
            if (duty > DUTY_MIN) {
                duty -= DUTY_STEP;
            }
        }
        // Within hysteresis band - do nothing

        pwm_set_gpio_level(PWM_PIN, duty);

        // Print every 50 loops (~2Hz)
        if (++loop_count >= 50) {
            loop_count = 0;
            float adc_voltage = adc_raw * 3.3f / 4096.0f;
            float vout = adc_voltage * 4.3f;  // Undo divider
            printf("ADC: %u  Vout: %.2fV  Duty: %u (%.1f%%)\n",
                   adc_raw, vout, duty, duty * 100.0f / (PWM_WRAP + 1));
        }

        sleep_ms(10);
    }

    return 0;
}
