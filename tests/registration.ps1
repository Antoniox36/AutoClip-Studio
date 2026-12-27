param()
$ErrorActionPreference='Stop'
$homeDir=Join-Path $env:LOCALAPPDATA 'AutoClipStudio\1.4'
$program=Join-Path $homeDir 'AutoClip.exe'
$remove=Join-Path $homeDir 'Desinstalar AutoClip 1.4.exe'
$reg=Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\AutoClipStudio-1.4'
if ($reg.DisplayName -ne 'AutoClip Studio 1.4' -or $reg.DisplayVersion -ne '1.4.0' -or $reg.InstallLocation -ne $homeDir -or $reg.DisplayIcon -ne $program -or $reg.UninstallString -ne ('"'+$remove+'" --uninstall')) {throw 'Registro incompleto'}
foreach($file in $program,$remove,(Join-Path $homeDir 'app\inicio.pyw'),(Join-Path $homeDir 'runtime\pythonw.exe')){
    if(!(Test-Path -LiteralPath $file -PathType Leaf)){throw "Falta $file"}
}
$shell=New-Object -ComObject WScript.Shell
foreach($folder in 'Programs','DesktopDirectory'){
    $path=Join-Path ([Environment]::GetFolderPath($folder)) 'AutoClip Studio 1.4.lnk'
    if (!(Test-Path -LiteralPath $path)){
        if($folder -eq 'DesktopDirectory'){continue}
        throw "Falta $path"
    }
    if ($shell.CreateShortcut($path).TargetPath -ne $program){throw "Destino incorrecto en $path"}
    Write-Output "$folder OK"
}
Write-Output 'AutoClip Studio 1.4 registered OK'
