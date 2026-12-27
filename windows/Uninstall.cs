using System;
using System.IO;
using System.Reflection;
using System.Diagnostics;
using System.Security.Cryptography;
using System.Collections.Generic;
using Microsoft.Win32;
using System.Windows.Forms;

static class Maintenance {
    const string key=@"Software\Microsoft\Windows\CurrentVersion\Uninstall\AutoClipStudio-1.4";
    public const string name="Desinstalar AutoClip 1.4.exe";
    static Dictionary<string,string> Values(string home) {
        return new Dictionary<string,string>{
            {"DisplayName","AutoClip Studio 1.4"},
            {"DisplayVersion","1.4.0"},
            {"InstallLocation",home},
            {"DisplayIcon",Path.Combine(home,"AutoClip.exe")},
            {"UninstallString","\""+Path.Combine(home,name)+"\" --uninstall"}
        };
    }
    public static bool Registered(string home) {
        using(var reg=Registry.CurrentUser.OpenSubKey(key)){
            if(reg==null)return false;
            foreach(var pair in Values(home))
                if(!String.Equals(reg.GetValue(pair.Key) as string,pair.Value,StringComparison.OrdinalIgnoreCase))return false;
            return Object.Equals(reg.GetValue("NoModify"),1)&&Object.Equals(reg.GetValue("NoRepair"),1);
        }
    }
    public static void Register(string home){
        foreach(string file in new[]{"AutoClip.exe",name,@"runtime\pythonw.exe",@"app\inicio.pyw"})
            if(!File.Exists(Path.Combine(home,file)))throw new FileNotFoundException("Instalación incompleta. Falta "+file);
        using(var reg=Registry.CurrentUser.CreateSubKey(key)){
            foreach(var pair in Values(home))reg.SetValue(pair.Key,pair.Value,RegistryValueKind.String);
            reg.SetValue("NoModify",1,RegistryValueKind.DWord);
            reg.SetValue("NoRepair",1,RegistryValueKind.DWord);
        }
        if(!Registered(home))throw new IOException("Windows no confirmó el registro de la aplicación.");
    }
    public static void Launch(string home){
        string temp=Path.Combine(Path.GetTempPath(),"AutoClip-remove-"+Guid.NewGuid().ToString("N")+".exe");
        File.Copy(Path.Combine(home,name),temp,false);
        Process.Start(new ProcessStartInfo(temp,"--confirm-remove"){UseShellExecute=false});
    }
    static string Digest(string path){
        using(var file=File.OpenRead(path))
        using(var hash=SHA256.Create())return BitConverter.ToString(hash.ComputeHash(file)).Replace("-","");
    }
    static bool Linked(string path){
        return (File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0;
    }
    static void Unlink(string folder,string home){
        string link=Path.Combine(folder,"AutoClip Studio 1.4.lnk");
        if(!File.Exists(link)||Linked(link))return;
        dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        dynamic shortcut=shell.CreateShortcut(link);
        if(String.Equals(shortcut.TargetPath,Path.Combine(home,"AutoClip.exe"),StringComparison.OrdinalIgnoreCase))File.Delete(link);
    }
    public static void Unregister(string home){
        Unlink(Environment.GetFolderPath(Environment.SpecialFolder.Programs),home);
        Unlink(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory),home);
        using(var reg=Registry.CurrentUser.OpenSubKey(key)){
            if(reg==null||!String.Equals(reg.GetValue("InstallLocation") as string,home,StringComparison.OrdinalIgnoreCase))return;
        }
        Registry.CurrentUser.DeleteSubKey(key,false);
    }
    // Only bundled files whose bytes still match the package may be removed.
    public static int Remove(string home,bool clear,Action<int,string> notify){
        home=Path.GetFullPath(home);
        string root=Path.GetDirectoryName(home);
        if(Path.GetFileName(home)!="1.4"||Path.GetFileName(root)!="AutoClipStudio"||Linked(root)||Linked(home))
            throw new IOException("No se reconoce la carpeta de AutoClip Studio 1.4.");
        string self=Path.Combine(home,name);
        if(!File.Exists(self)||Linked(self)||Digest(self)!=Digest(Application.ExecutablePath))
            throw new IOException("Usa el desinstalador de la versión instalada.");
        var files=new List<string>();
        var dirs=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        int kept=0;
        using(var manifest=new StreamReader(Assembly.GetExecutingAssembly().GetManifestResourceStream("files.txt"))){
            string line;
            while((line=manifest.ReadLine())!=null){
                string file=Path.GetFullPath(Path.Combine(home,line.Substring(65)));
                if(!file.StartsWith(home+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))throw new InvalidDataException();
                if(!File.Exists(file))continue;
                for(string dir=Path.GetDirectoryName(file);dir!=home;dir=Path.GetDirectoryName(dir)){
                    if(Linked(dir))throw new IOException("Se encontró una carpeta enlazada. No se quitó la aplicación.");
                    dirs.Add(dir);
                }
                if(Linked(file)||Digest(file)!=line.Substring(0,64)){kept++;continue;}
                files.Add(file);
            }
        }
        // Verify exclusive access before changing the installation.
        foreach(string file in files)using(var f=File.Open(file,FileMode.Open,FileAccess.Read,FileShare.None)){}
        int i=0;
        foreach(string file in files){
            File.Delete(file);
            if(++i%150==0)notify(15+80*i/files.Count,"Quitando los componentes de AutoClip…");
        }
        if(clear){
            string data=Path.Combine(root,"Data");
            if(Directory.Exists(data)&&!Linked(data)){
                foreach(string item in new[]{"ajustes.json","exportaciones09.json","ultimo-error.log"}){
                    string path=Path.Combine(data,item);
                    if(File.Exists(path)&&!Linked(path))File.Delete(path);
                }
            }
        }
        var ordered=new List<string>(dirs);
        ordered.Sort((a,b)=>b.Length.CompareTo(a.Length));
        foreach(string dir in ordered)if(Directory.GetFileSystemEntries(dir).Length==0)Directory.Delete(dir,false);
        File.Delete(self);
        if(Directory.GetFileSystemEntries(home).Length==0)Directory.Delete(home,false);
        return kept;
    }
}
