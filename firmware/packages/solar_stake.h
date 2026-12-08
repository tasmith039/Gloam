#pragma once
// The solar path stake's day (hardware/solar-stake): what to do each time it wakes.
//
// It sleeps nearly all the time. In the day it wakes every day_check to read the panel; two readings in a row under
// dusk_v are dusk. At dusk it turns the light on, holds the light's pin on, and sleeps for the whole glow: the pin
// stays held through deep sleep, so the light glows while the XIAO draws microamps. It wakes at the end of the glow,
// lets the pin go, and wakes every night_check until the panel says it's morning. It reports to Home Assistant at
// dusk, when the glow ends, at dawn, and every report_every day checks; the other wake-ups never start the radio.
//
// step() is the whole decision, with nothing of ESPHome in it: hardware/solar-stake/solar_stake.py has the same
// logic as stake_step(), and tools/check_parity.py compiles this file and runs the two side by side.

#include <cstdint>

namespace stake {

enum Phase : uint8_t { DAY = 0, GLOW = 1, NIGHT = 2 };

struct Settings {
  float dusk_v;              // the panel under this, twice running, is dusk
  float dawn_v;              // and over this is morning
  float low_v;               // the cell under this at dusk: no glow tonight
  uint32_t glow_s;           // it glows this long from dusk
  uint32_t day_check_s;      // in the day it wakes this often
  uint32_t night_check_s;    // after the glow, this often
  uint16_t report_every;     // day checks between reports
  bool glow_enabled;
};

struct State {
  uint8_t phase;
  uint8_t dark;              // day checks in a row under dusk_v
  uint16_t since_report;     // day checks since the last report
};

struct Step {
  State next;
  bool glow;                 // turn the light on and hold it
  bool report;               // join Thread and report before sleeping
  uint32_t sleep_s;
};

inline Step step(State s, float panel_v, float cell_v, const Settings &k) {
  if (s.phase == GLOW)       // woken at the end of the glow
    return {{NIGHT, 0, 0}, false, true, k.night_check_s};
  if (s.phase == NIGHT) {
    if (panel_v > k.dawn_v)
      return {{DAY, 0, 0}, false, true, k.day_check_s};
    return {{NIGHT, 0, 0}, false, false, k.night_check_s};
  }
  const uint8_t dark = panel_v < k.dusk_v ? (uint8_t) (s.dark < 255 ? s.dark + 1 : 255) : 0;
  if (dark >= 2) {
    const bool glow = k.glow_enabled && cell_v >= k.low_v && k.glow_s > 0;
    return {{(uint8_t) (glow ? GLOW : NIGHT), 0, 0}, glow, true, glow ? k.glow_s : k.night_check_s};
  }
  const uint16_t since = s.since_report < 65535 ? s.since_report + 1 : 65535;
  const bool report = since >= k.report_every;
  return {{DAY, dark, (uint16_t) (report ? 0 : since)}, false, report, k.day_check_s};
}

}  // namespace stake

#ifdef USE_ESP32
#include "esp_attr.h"
#include "driver/gpio.h"

namespace stake {

// Kept in the RTC's memory through deep sleep; a power-up or a reset starts it afresh, in the day.
static RTC_DATA_ATTR State rtc_state = {DAY, 0, 0};
static RTC_DATA_ATTR bool rtc_glowing = false;

// The light's MOSFET gate: driven high and held, so it stays on through deep sleep. The 100 k pull-down on the board
// holds it off whenever the pin isn't driven.
inline void light_hold(int pin) {
  const gpio_num_t p = (gpio_num_t) pin;
  gpio_hold_dis(p);
  gpio_reset_pin(p);
  gpio_set_direction(p, GPIO_MODE_OUTPUT);
  gpio_set_level(p, 1);
  gpio_hold_en(p);
  rtc_glowing = true;
}

inline void light_release(int pin) {
  const gpio_num_t p = (gpio_num_t) pin;
  gpio_hold_dis(p);
  gpio_set_level(p, 0);
  rtc_glowing = false;
}

}  // namespace stake
#endif
