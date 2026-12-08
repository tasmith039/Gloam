// The glow chain's sums: a chain of step boards (hardware/step-light/board), each one pixel, painted from two
// levels, white and amber, and an optional ripple that moves over them like light through water.
// hardware/pond-light/pond_light.py does the same sums (ripple()), and so do its viewer and planner: keep them in step
// (tools/check_parity.py checks).
#pragma once
#include <cmath>
#include <cstdint>

namespace glow {

// A share of full, 0 to 1, as a WS2811 byte.
inline uint8_t to_byte(double x) {
  if (x < 0) x = 0;
  if (x > 1) x = 1;
  return static_cast<uint8_t>(std::floor(x * 255 + 0.5));
}

// How bright light i is just now under the ripple: between 1 - depth and 1. Two waves of different lengths, so it
// doesn't repeat for a while, each light a little behind the one before.
inline double ripple(double t_ms, int i, double period_ms, double depth) {
  if (period_ms <= 0 || depth <= 0) return 1.0;
  const double tau = 6.283185307179586;
  const double ph = t_ms / period_ms + 0.37 * i;
  const double s = 0.5 * std::sin(tau * ph) + 0.3 * std::sin(tau * (2.7 * ph + 0.21 * i));
  return 1.0 - depth * (0.5 + 0.5 * s / 0.8);
}

// The evening's phase: 0 day, 1 from dusk until lights-off (white), 2 from lights-off until dawn (amber). Times are
// minutes after midnight; lights-off may be after midnight.
inline int phase(bool dark, int now_min, int off_min) {
  if (!dark) return 0;
  const bool before_off = off_min >= 12 * 60 ? (now_min >= 12 * 60 && now_min < off_min)
                                             : (now_min >= 12 * 60 || now_min < off_min);
  return before_off ? 1 : 2;
}

}  // namespace glow
