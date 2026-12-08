#pragma once
// The portable workshop light's brightness cap (hardware/workshop-light): the most the light may be just now.
//
// Two things hold it down. The heat sink: up to hot_c the light may be anything; from hot_c to cut_c the cap falls in
// a line to hot_floor, and stays there above cut_c. The pack: each cell under low_v caps it at low_cap, and under
// empty_v the light goes off, before the BMS cuts the pack.
//
// cap() has nothing of ESPHome in it: hardware/workshop-light/workshop_light.py has the same sums as
// brightness_cap(), and tools/check_parity.py compiles this file and runs the two side by side. A reading that isn't
// there yet (NaN) doesn't hold the light down.

#include <cmath>

namespace workshop {

struct Settings {
  float hot_c;       // the heat sink over this, °C: start to dim
  float cut_c;       // and at this, down to hot_floor
  float hot_floor;   // the least the heat lets it be
  float low_v;       // each cell under this: cap it at low_cap
  float low_cap;
  float empty_v;     // each cell under this: off
};

inline float cap(float temp_c, float cell_v, const Settings &k) {
  float c = 1.0f;
  if (!std::isnan(temp_c) && temp_c > k.hot_c) {
    const float u = (temp_c - k.hot_c) / (k.cut_c - k.hot_c);
    c = u >= 1.0f ? k.hot_floor : 1.0f - u * (1.0f - k.hot_floor);
  }
  if (!std::isnan(cell_v)) {
    if (cell_v < k.empty_v) return 0.0f;
    if (cell_v < k.low_v && k.low_cap < c) c = k.low_cap;
  }
  return c;
}

}  // namespace workshop
