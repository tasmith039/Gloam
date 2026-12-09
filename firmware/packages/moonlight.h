#pragma once
// The tree downlight's Breeze effect (hardware/tree-downlight): each LED's brightness at a moment.
//
// V2's five rings (1, 8, 12, 16 and 24 LEDs, chained from the centre out) dim a little on the side a gust covers.
// The gust's strength comes and goes over `period` seconds, and the side it covers swings to and fro, so the pool on
// the lawn stirs as light through moving leaves does. Outer LEDs dim more than inner ones.
//
// breeze() has nothing of ESPHome in it: hardware/tree-downlight/tree_downlight.py has the same sums as breeze(), and
// tools/check_parity.py compiles this file and runs the two side by side.

#include <cmath>

namespace moon {

constexpr int RINGS = 5;
constexpr int RING_N[RINGS] = {1, 8, 12, 16, 24};
constexpr float RING_R[RINGS] = {2.5f, 10.5f, 16.5f, 23.0f, 29.6f};     // mm, each ring's LEDs from the centre
constexpr int LEDS = 61;

// LED i's brightness, 0 to 1, t seconds into the effect
inline float breeze(float t, int i, float period, float depth) {
  const float pi = 3.14159265358979f;
  const float w = 2.0f * pi / period;
  const float gust = 0.5f + 0.3f * std::sin(w * t) + 0.2f * std::sin(2.7f * w * t + 1.3f);
  const float phi = 0.6f * std::sin(0.43f * w * t);
  int ring = 0, k = i;
  while (ring < RINGS - 1 && k >= RING_N[ring]) k -= RING_N[ring++];
  const float rho = RING_R[ring] / RING_R[RINGS - 1];
  const float a = 2.0f * pi * k / RING_N[ring] + pi / 2.0f;
  return 1.0f - depth * gust * 0.5f * (1.0f + rho * std::cos(a - phi));
}

}  // namespace moon
