#include <stdio.h>
#include "pico/stdlib.h"
#include "hardware/adc.h"
#include "hardware/pwm.h"

// Configuration
#define PWM_FREQ_HZ 100000  // PWM frequency in Hz (100kHz)
#define ADC_SAMPLES 10      // Number of ADC samples to average
#define ADC_SAMPLE_DELAY_US 10  // Microseconds between samples

// Pin definitions
#define FEEDBACK_PIN 40     // GPIO40 = ADC0 - voltage divider from Vout
#define FEEDBACK_ADC_CH 0   // ADC channel 0
#define PWM_PIN 15          // PWM output pin

// PWM calculation constants (150MHz system clock on RP2350)
#define SYS_CLK_HZ 150000000
#define PWM_WRAP 1249     // 1250 counts for good resolution
#define PWM_CLKDIV ((float)SYS_CLK_HZ / (PWM_FREQ_HZ * (PWM_WRAP + 1)))

// PID control parameters
// Voltage divider: 33k + 10k = divide by 4.3
// At 9V output: 9V / 4.3 = 2.09V at ADC
// ADC value: 2.09V / 3.3V * 4096 = 2597
#define TARGET_ADC 2700  // Target ~9V output

// PID gains - TUNE THESE (discrete-time, tuned for ~1.6kHz loop rate)
#define KP 4.5f             // Proportional gain
#define KI 0.01f            // Integral gain (per loop iteration)
#define KD 0.0f             // Derivative gain (disabled)

// Safety limits
#define DUTY_MIN 0          // Minimum duty cycle
#define DUTY_MAX 1100       // Max ~88% - never go to 100% on boost converter!

// Software low-pass filter (exponential moving average)
#define ADC_FILTER_ALPHA 0.002f  // Very strong filtering (~300ms time constant)

// Read ADC with oversampling
uint16_t adc_read_averaged(void) {
    uint32_t sum = 0;
    for (int i = 0; i < ADC_SAMPLES; i++) {
        sum += adc_read();
        sleep_us(ADC_SAMPLE_DELAY_US);
    }
    return sum / ADC_SAMPLES;
}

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

    // PID state
    float integral = 0.0f;
    float last_error = 0.0f;
    uint32_t loop_count = 0;

    // Filtered ADC value (initialize with first reading)
    float adc_filtered = (float)adc_read_averaged();

    while (true) {
        uint16_t adc_raw = adc_read_averaged();

        // Exponential moving average filter
        adc_filtered = ADC_FILTER_ALPHA * adc_raw + (1.0f - ADC_FILTER_ALPHA) * adc_filtered;

        // PID control
        float error = TARGET_ADC - adc_filtered;  // Positive = need more voltage

        // Deadband - ignore small errors to prevent hunting
        if (error > -10 && error < 10) error = 0;

        // Proportional
        float p_term = KP * error;

        // Integral accumulator
        integral += error;
        float i_term = KI * integral;

        // Derivative
        float d_term = KD * (error - last_error);
        last_error = error;

        // Calculate duty cycle
        float duty_f = p_term + i_term + d_term;

        // Clamp with back-calculation anti-windup
        if (duty_f > DUTY_MAX) {
            duty_f = DUTY_MAX;
            if (KI > 0) integral = (DUTY_MAX - p_term - d_term) / KI;
        } else if (duty_f < DUTY_MIN) {
            duty_f = DUTY_MIN;
            if (KI > 0) integral = (DUTY_MIN - p_term - d_term) / KI;
        }
        uint16_t duty = (uint16_t)duty_f;

        pwm_set_gpio_level(PWM_PIN, duty);

        // Print every 50 loops (~2Hz)
        if (++loop_count >= 1000) {
            loop_count = 0;
            float adc_voltage = adc_filtered * 3.3f / 4096.0f;
            float vout = adc_voltage * 4.1f;  // Undo divider
            printf("raw:%u filt:%.0f Vout:%.2fV Duty:%u (%.1f%%) err:%.0f I:%.1f\n",
                   adc_raw, adc_filtered, vout, duty, duty * 100.0f / (PWM_WRAP + 1),
                   error, i_term);
        }

        sleep_us(500);
    }

    return 0;
}
