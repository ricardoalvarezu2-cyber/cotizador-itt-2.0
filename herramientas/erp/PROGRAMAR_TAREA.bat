@echo off
rem Programa ACTUALIZAR.bat para que corra solo todos los dias (Programador de tareas de Windows).
rem Corre con el usuario que esta usando la PC, cuando tiene la sesion iniciada (asi ve la unidad de red).
cd /d "%~dp0"
set "HORA=07:00"
set /p "HORA=Hora diaria (HH:MM, Enter = 07:00): "
if "%HORA%"=="" set "HORA=07:00"
schtasks /Create /TN "Cotizador ITT - Actualizar ERP" /TR "\"%~dp0ACTUALIZAR.bat\" /auto" /SC DAILY /ST %HORA% /F
if errorlevel 1 (
  echo.
  echo No se pudo programar. Copia el mensaje de arriba y mandaselo a Claude.
) else (
  echo.
  echo Listo: ACTUALIZAR.bat corre solo todos los dias a las %HORA%.
  echo El resultado de cada corrida queda en actualizar.log, en esta carpeta.
  echo Para sacarlo: schtasks /Delete /TN "Cotizador ITT - Actualizar ERP" /F
)
pause
