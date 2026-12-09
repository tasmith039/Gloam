#pragma once
// The post caps' Procession effect (hardware/post-cap): each bullet's brightness at a moment.
//
// Each cap is five WS2811 bullets in the chain: its four downlights, then its lantern. A glow walks along the fence a
// post every `period` seconds, in from before the first post and out past the last; each cap's lantern lights as it
// passes and its downlights follow a moment later. Every cap keeps `glow` of full while the glow is elsewhere.
//
// procession() has nothing of ESPHome in it: hardware/post-cap/post_cap.py has the same sums, and so does its viewer;
// tools/check_parity.py compiles this file and runs them side by side.

#include <cmath>

namespace postcap {

constexpr int POST_PIX = 5;          // four downlights and the lantern
constexpr int LANTERN = 4;           // the lantern is the last of each post's five
constexpr float WIDTH = 0.7f;        // the glow's width, in posts
constexpr float LAG = 0.35f;         // the downlights follow the lantern by this much of a post

// Bullet i's brightness, 0 to 1, t seconds into the effect, on a fence of `posts` caps
inline float procession(float t, int i, int posts, float period, float glow) {
  const float span = posts + 2.0f;
  const float pos = std::fmod(t / period, span) - 1.0f;
  const int p = i / POST_PIX, k = i % POST_PIX;
  const float lag = k == LANTERN ? 0.0f : LAG;
  const float dx = p - (pos - lag);
  return glow + (1.0f - glow) * std::exp(-dx * dx / (2.0f * WIDTH * WIDTH));
}

}  // namespace postcap
