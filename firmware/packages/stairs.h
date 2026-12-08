#pragma once
// The step light's sweep (hardware/step-light): which steps are lit, and how brightly, at a given moment.
//
// Each step is one WS2811 pixel. When a sensor sees someone and the stair is dark, the steps light in turn from that
// end, step_ms apart, each fading up over fade_ms. Every sighting from either end restarts the stay; stay_ms after the
// last one the steps go out in the same order they came on.
//
// Step 0 is the bottom step. The chain starts at the top, nearest the box, so pixel p is step n - 1 - p.
//
// Nothing of ESPHome is in here: hardware/step-light/step_light.py has the same sums (ramp, step_level, sweep_done,
// motion, to_byte), and tools/check_parity.py compiles this file and runs the two side by side.

#include <cmath>
#include <cstdint>

namespace stairs {

struct State {
  double t_on = -1e9;        // when the current sweep started, ms
  bool up = true;            // it started at the bottom
  double t_last = -1e9;      // the last sighting, ms
};

// 0 before the start, 1 once the fade is over.
inline double ramp(double dt, double fade) {
  if (dt <= 0) return 0.0;
  if (fade <= 0 || dt >= fade) return 1.0;
  return dt / fade;
}

// Step i's walking light, 0 to 1, at time t.
inline double level(double t, const State &s, int i, int n, double step_ms, double fade_ms, double stay_ms) {
  const int k = s.up ? i : n - 1 - i;
  const double on = ramp(t - s.t_on - k * step_ms, fade_ms);
  const double off = ramp(t - s.t_last - stay_ms - k * step_ms, fade_ms);
  return std::fmin(on, 1.0 - off);
}

// When the last step has gone out.
inline double sweep_done(double t_last, int n, double step_ms, double fade_ms, double stay_ms) {
  return t_last + stay_ms + (n - 1) * step_ms + fade_ms;
}

// A sensor saw someone. If the stair is dark, a new sweep starts from that end; either way the stay restarts.
inline void motion(State &s, double t, bool from_bottom, int n, double step_ms, double fade_ms, double stay_ms) {
  if (t >= sweep_done(s.t_last, n, step_ms, fade_ms, stay_ms)) {
    s.t_on = t;
    s.up = from_bottom;
  }
  s.t_last = t;
}

inline uint8_t to_byte(double x) {
  x = std::fmin(std::fmax(x, 0.0), 1.0);
  return (uint8_t) std::floor(x * 255.0 + 0.5);
}

// millis() as a double that doesn't wrap after 49 days.
inline double now_ms(uint32_t m) {
  static uint32_t last = 0;
  static double wraps = 0;
  if (m < last) wraps += 4294967296.0;
  last = m;
  return wraps + m;
}

}  // namespace stairs
