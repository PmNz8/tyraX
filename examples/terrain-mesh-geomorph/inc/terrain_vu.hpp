#pragma once

namespace Tyra {
class StaticPipeline;
class Vec4;
class Color;
}

namespace terrainvu {
void install(Tyra::StaticPipeline& pipeline, bool withWirePrograms);
void weight(Tyra::StaticPipeline& pipeline, float weight);
void registerBounds(const Tyra::Vec4* base, const Tyra::Color* delta, unsigned count);
}
