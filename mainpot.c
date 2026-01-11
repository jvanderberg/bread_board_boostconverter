#include <stdio.h>
#include "pico/stdlib.h"
#include "hardware/adc.h"
#include "hardware/pwm.h"

// Configuration
#define PWM_FREQ_HZ 100000  // PWM frequency in Hz (100kHz default)
#define ADC_FILTER_ALPHA 0.05f  // Exponential filter coefficient (0.01=heavy, 0.1=light)

// Pin definitions
#define POT_PIN 40      // GPIO40 = ADC0 on RP2350B
#define POT_ADC_CH 0    // ADC channel 0
#define PWM_PIN 15      // PWM output pin

// PWM calculation constants (150MHz system clock on RP2350)
#define SYS_CLK_HZ 150000000
#define PWM_WRAP 1249   // 1250 counts for good resolution
#define PWM_CLKDIV ((float)SYS_CLK_HZ / (PWM_FREQ_HZ * (PWM_WRAP + 1)))

int main() {
    stdio_init_all();

    // Initialize ADC
    adc_init();
    adc_gpio_init(POT_PIN);
    adc_select_input(POT_ADC_CH);

    // Initialize PWM
    gpio_set_function(PWM_PIN, GPIO_FUNC_PWM);
    uint slice_num = pwm_gpio_to_slice_num(PWM_PIN);

    // Configure PWM frequency
    pwm_set_clkdiv(slice_num, PWM_CLKDIV);
    pwm_set_wrap(slice_num, PWM_WRAP);
    pwm_set_enabled(slice_num, true);

    float filtered_adc = adc_read();  // Initialize with first reading

    while (true) {
        uint16_t adc_raw = adc_read();
        filtered_adc = ADC_FILTER_ALPHA * adc_raw + (1.0f - ADC_FILTER_ALPHA) * filtered_adc;

        uint16_t duty = ((uint16_t)filtered_adc * (PWM_WRAP + 1)) / 4096;
        pwm_set_gpio_level(PWM_PIN, duty);

        printf("ADC: %u  Filtered: %.0f  Duty: %u\n", adc_raw, filtered_adc, duty);
        sleep_ms(10);
    }

    return 0;
}
