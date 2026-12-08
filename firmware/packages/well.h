#pragma once
// The well light's heat cap (hardware/well-light): the most the lamp may be just now, from the temperature on its back.
//
// Up to hot_c the lamp may be anything; from hot_c to cut_c the cap falls in a line to floor, and stays there; at off_c
// and over, the lamp goes off. A reading that isn't there (NaN) doesn't hold it down.
//
// cap() has nothing of ESPHome in it: hardware/well-light/well_light.py has the same sums as heat_cap(), and
// tools/check_parity.py compiles this file and runs the two side by side.

#include <cmath>

namespace well {

struct Settings {
  float hot_c;   // the lamp's back over this, °C: start to dim
  float cut_c;   // and at this, down to floor
  float floor;   // the least the heat lets it be, short of off
  float off_c;   // at this, off
};

inline float cap(float temp_c, const Settings &k) {
  if (std::isnan(temp_c)) return 1.0f;
  if (temp_c >= k.off_c) return 0.0f;
  if (temp_c <= k.hot_c) return 1.0f;
  const float u = (temp_c - k.hot_c) / (k.cut_c - k.hot_c);
  return u >= 1.0f ? k.floor : 1.0f - u * (1.0f - k.floor);
}

}  // namespace well
