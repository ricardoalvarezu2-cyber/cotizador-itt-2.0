@echo off
rem Programa ACTUALIZAR.bat para que corra solo todos los dias (Programador de tareas de Windows).
rem Si a esa hora la PC esta apagada, corre apenas se prende y se inicia la sesion (StartWhenAvailable).
rem Corre con el usuario que esta usando la PC, con la sesion iniciada (asi ve la unidad de red).
cd /d "%~dp0"
set "HORA=07:00"
set /p "HORA=Hora diaria (HH:MM, Enter = 07:00): "
if "%HORA%"=="" set "HORA=07:00"
set "CRUCE_DIR=%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; try { $d = $env:CRUCE_DIR; $a = New-ScheduledTaskAction -Execute (Join-Path $d 'ACTUALIZAR.bat') -Argument '/auto' -WorkingDirectory $d; $t = New-ScheduledTaskTrigger -Daily -At $env:HORA; $s = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 2); Register-ScheduledTask -TaskName 'Cotizador ITT - Actualizar ERP' -Action $a -Trigger $t -Settings $s -Force | Out-Null; Write-Host ''; Write-Host ('Listo: ACTUALIZAR.bat corre solo todos los dias a las ' + $env:HORA + '.') -ForegroundColor Green; Write-Host 'Si a esa hora la PC esta apagada, corre apenas la prendas e inicies sesion.'; Write-Host 'El resultado de cada corrida queda en actualizar.log, en esta carpeta.'; Write-Host 'Para sacarlo: Programador de tareas > Cotizador ITT - Actualizar ERP > Eliminar.' } catch { Write-Host ''; Write-Host ('No se pudo programar: ' + $_.Exception.Message) -ForegroundColor Red; Write-Host 'Copia el mensaje y mandaselo a Claude.' }"
pause
