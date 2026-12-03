#pragma once
#include <tyra>
#include <cstdint>

namespace flight {
struct State {
  float x=0, y=0, z=0, yaw=0, pitch=0, roll=0;
  float vx=0, vy=0, vz=0, speed=0, wanted=0, agl=0, throttle=0;
  float speedLimit=15, brakeDistance=0, minimumClearance=99999;
  bool exact=false, dataLimited=false, held=false, contact=false;
  unsigned fineRequests=0;
};
const State& state();
bool initialise();
void update(Tyra::Pad& pad, float seconds, int trial, float routeTime);
void camera(Tyra::Vec4& eye, Tyra::Vec4& at);
void drawCraft(Tyra::StaticPipeline& pipe, const Tyra::StaPipInfoBag& world);
float routeDuration();
void restart();
}
