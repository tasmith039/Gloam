#pragma once
// Power cap for the spotlight's addressable LEDs (the RGBW ring and the bullet pixels).
//
// The head is sealed, so the LEDs have to stay near 2 W. ESPHome has no power limit for
// addressable lights, so the light's on_state calls cap_power(), which turns the brightness
// down whenever a new setting would draw more than the cap.

#include <cmath>
#include "esphome.h"

namespace spotlight {

using esphome::light::LightState;

// Estimated LED power for the light's new (target) settings, worked out the way ESPHome
// drives addressable LEDs: each channel gets (value x brightness) ^ gamma, and RGB values
// are scaled by the colour brightness. channel_watts is one channel at full on every LED.
// An effect picks its own colours, so with one running, assume every channel is at full.
inline float led_watts(LightState *light, float channel_watts, int channels) {
  const auto &v = light->remote_values;
  if (!v.is_on())
    return 0.0f;
  const float gamma = light->get_gamma_correct() > 0.0f ? light->get_gamma_correct() : 1.0f;
  const float brightness = v.get_brightness();
  if (light->get_current_effect_index() != 0)
    return channel_watts * channels * powf(brightness, gamma);
  const float rgb = brightness * v.get_color_brightness();
  float sum = powf(rgb * v.get_red(), gamma) + powf(rgb * v.get_green(), gamma) +
              powf(rgb * v.get_blue(), gamma);
  if (channels == 4)
    sum += powf(brightness * v.get_white(), gamma);
  return channel_watts * sum;
}

// Run from the light's on_state. If the new settings would draw more than max_watts, lower
// the brightness so they don't. Every channel scales with brightness ^ gamma, so one step
// lands on the cap. Home Assistant then shows the lower brightness.
inline void cap_power(LightState *light, float channel_watts, int channels, float max_watts) {
  static bool capping = false;  // the brightness change below runs on_state again
  if (capping)
    return;
  const float watts = led_watts(light, channel_watts, channels);
  if (watts <= max_watts * 1.01f)
    return;
  const float gamma = light->get_gamma_correct() > 0.0f ? light->get_gamma_correct() : 1.0f;
  const float was = light->remote_values.get_brightness();
  const float now = was * powf(max_watts / watts, 1.0f / gamma);
  ESP_LOGI("power_cap", "%.1f W is over the %.1f W cap: brightness %.0f%% -> %.0f%%", watts, max_watts,
           was * 100.0f, now * 100.0f);
  capping = true;
  auto call = light->make_call();
  call.set_brightness(now);
  call.perform();
  capping = false;
}

}  // namespace spotlight
