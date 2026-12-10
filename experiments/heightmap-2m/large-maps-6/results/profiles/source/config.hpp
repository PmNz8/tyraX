#pragma once
// The same geometry is compiled for the observer and for native validation.
#ifndef H5_MODE
#define H5_MODE 6
#endif
#ifndef H5_VALIDATE
#define H5_VALIDATE 1
#endif
#define H5_FAST (H5_MODE>=3)
#define H5_REUSE (H5_MODE>=4)
#define H5_DIRECT (H5_MODE>=5 && defined_ee)
#define H5_INDEX (H5_MODE>=8)
#define H6_BOUNDS (H5_MODE==10 || H5_MODE==12 || H5_MODE==14)
#define H6_BATCH (H5_MODE==9 || H5_MODE==12 || H5_MODE==14)
#define H6_LIST (H5_MODE==11 || H5_MODE==12 || H5_MODE==14)
#define H6_PROFILE (H5_MODE==13 || H5_MODE==14)
#include "timers.hpp"
#define H5_FIXED (H5_MODE==6 || H5_INDEX)
#ifdef _EE
#define defined_ee 1
#else
#define defined_ee 0
#endif
namespace study {
inline constexpr bool Stats=H5_VALIDATE||H5_MODE<2;
inline constexpr bool Motion=H5_VALIDATE||H5_MODE==0;
}
