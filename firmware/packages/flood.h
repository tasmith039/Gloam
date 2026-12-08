#pragma once
// The motion flood's logic (hardware/flood-light): when the lamps come on, how long they stay, and the glow between.
//
// After dark, the PIR brings the light on: with the radar seeing someone within reach as well, if need_both. While
// it's on, either of them keeps it on; hold s after the last sighting it goes back to the evening's glow, or off after
// the evening. Daylight turns it off. step() returns the brightness, 0 to 1.
//
// step() has nothing of ESPHome in it: hardware/flood-light/flood_light.py has the same sums as flood_step(), and
// tools/check_parity.py compiles this file and runs the two side by side. The viewer and the coverage planner do the
// same in JavaScript.

#include <cstdint>

namespace flood {

struct Settings {
  double hold_s;    // on this long after the last sighting
  double range_m;   // the radar's reach that counts
  bool need_both;   // the PIR and the radar both, to come on
  double glow;      // the evening's glow, 0 to 1
  double full;      // on, 0 to 1
};

struct State {
  bool on = false;
  double last = -1e9;   // s, the last sighting while on
};

// pir: the PIR's output. dist: the radar's nearest target in metres, or -1 for none. dark: the sun is down. evening:
// dark and before "Lights off at".
inline double step(State &st, double t, bool pir, double dist, bool dark, bool evening, const Settings &k) {
  const bool seen = dist >= 0.0 && dist <= k.range_m;
  if (!dark) {
    st.on = false;
  } else if (pir && (seen || !k.need_both)) {
    st.on = true;
    st.last = t;
  } else if (st.on && (seen || pir)) {
    st.last = t;
  }
  if (st.on && t - st.last >= k.hold_s) st.on = false;
  if (st.on) return k.full;
  return (evening && dark) ? k.glow : 0.0;
}

// Seconds since boot from millis(), carried past its wrap at 49 days.
inline double now_s(uint32_t ms) {
  static uint32_t prev = 0;
  static uint64_t high = 0;
  if (ms < prev) high += (uint64_t(1) << 32);
  prev = ms;
  return double(high + ms) / 1000.0;
}

}  // namespace flood
