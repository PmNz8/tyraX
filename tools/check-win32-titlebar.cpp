// Link this probe with the checkout's src/platform.cpp, GLFW, OpenGL and the
// editor's Win32 system libraries. Run on a visible Windows desktop. The
// return code is zero when both strips match Win32 client coordinates in all
// three window states. The static window placement avoids moving the mouse.
#define GLFW_EXPOSE_NATIVE_WIN32
#include <GLFW/glfw3.h>
#include <GLFW/glfw3native.h>
#include <dwmapi.h>
#include <cstdio>
#include "platform.hpp"

int main(int argc, char** argv) {
    const bool transientTopmost = argc > 1;
    if (!glfwInit()) return 2;
    glfwWindowHint(GLFW_MAXIMIZED, GLFW_TRUE);
    glfwWindowHint(GLFW_FOCUSED, GLFW_FALSE);
    GLFWwindow* win = glfwCreateWindow(800, 600, "TyraX caption regression test", nullptr, nullptr);
    if (!win) return 3;
    glfwMakeContextCurrent(win);
    glfwSwapInterval(0);
    if (!platform::mergeTitleBar(win)) return 4;
    HWND hwnd = glfwGetWin32Window(win);
    SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE);
    bool success = true;
    for (int phase=0; phase<3; ++phase) {
        if (transientTopmost) SetWindowPos(hwnd, HWND_NOTOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE);
        if (phase == 1) glfwRestoreWindow(win);
        if (phase == 2) glfwMaximizeWindow(win);
        if (transientTopmost) SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE);
        int w=0, h=0;
        for (int i=0; i<40; ++i) {
            glfwPollEvents();
            glfwGetFramebufferSize(win, &w, &h);
            glViewport(0, 0, w, h);
            glDisable(GL_SCISSOR_TEST);
            glClearColor(0, 0, 0, 1);
            glClear(GL_COLOR_BUFFER_BIT);
            glEnable(GL_SCISSOR_TEST);
            glScissor(40, h - 17, 80, 8);
            glClearColor(1, 0, 1, 1);
            glClear(GL_COLOR_BUFFER_BIT);
            glScissor(40, h - 347, 80, 8);
            glClearColor(0, 1, 1, 1);
            glClear(GL_COLOR_BUFFER_BIT);
            glDisable(GL_SCISSOR_TEST);
            glfwSwapBuffers(win);
            Sleep(14);
        }
        DwmFlush();
        POINT pos{0, 0};
        ClientToScreen(hwnd, &pos);
        HDC dc=GetDC(nullptr);
        auto band = [&](int y, COLORREF color) {
            return GetPixel(dc,pos.x+71,pos.y+y-1) != color &&
                   GetPixel(dc,pos.x+71,pos.y+y) == color &&
                   GetPixel(dc,pos.x+71,pos.y+y+7) == color &&
                   GetPixel(dc,pos.x+71,pos.y+y+8) != color &&
                   GetPixel(dc,pos.x+39,pos.y+y+4) != color &&
                   GetPixel(dc,pos.x+40,pos.y+y+4) == color;
        };
        const bool top=band(9, RGB(255,0,255));
        const bool body=band(339, RGB(0,255,255));
        ReleaseDC(nullptr,dc);
        RECT outer;
        GetWindowRect(hwnd,&outer);
        const bool max=IsZoomed(hwnd);
        MONITORINFO mi{sizeof(mi)}; GetMonitorInfoW(MonitorFromWindow(hwnd,MONITOR_DEFAULTTONEAREST), &mi);
        std::printf("outer=(%ld,%ld)-(%ld,%ld) work=(%ld,%ld)-(%ld,%ld) ",outer.left,outer.top,outer.right,outer.bottom,mi.rcWork.left,mi.rcWork.top,mi.rcWork.right,mi.rcWork.bottom);
        const bool topResize=max || SendMessageW(hwnd,WM_NCHITTEST,0,MAKELPARAM(pos.x+w/2,pos.y-1)) == HTTOP;
        const bool sysMenu=GetSystemMenu(hwnd,FALSE)!=nullptr;
        bool pass=(max==(phase!=1)) && top && body && topResize && sysMenu && (!max || (w==mi.rcWork.right-mi.rcWork.left && h==mi.rcWork.bottom-mi.rcWork.top));
        success &= pass;
        std::printf("phase=%d maximized=%d origin=%ld,%ld size=%dx%d top=%d body=%d resize=%d menu=%d pass=%d renderer=%s\n",
                    phase,max,pos.x,pos.y,w,h,top,body,topResize,sysMenu,pass,glGetString(GL_RENDERER));
        std::fflush(stdout);
    }
    glfwDestroyWindow(win);
    glfwTerminate();
    return success ? 0 : 1;
}
