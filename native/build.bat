@echo off
setlocal
if "%~1"=="" (
  echo Usage: native\build.bat PATH_TO_DIRT_TOWN_SDK
  exit /b 2
)
call "%~1\tools\vsenv.bat"
if errorlevel 1 exit /b %errorlevel%
pushd "%~dp0"
cl /nologo /std:c++20 /W4 /O2 /MT /EHsc /LD /I"%~1\sdk" materials.cpp /Fe:"..\mods\magic_hopper_materials\magic_hopper_materials.dll"
set "result=%errorlevel%"
if exist materials.obj del materials.obj
popd
exit /b %result%
