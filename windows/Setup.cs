using System;
using System.IO;
using System.IO.Compression;
using System.Drawing;
using System.Diagnostics;
using System.Windows.Forms;
using System.Reflection;
using System.Security.Cryptography;
using System.Threading.Tasks;
[assembly: AssemblyTitle("Instalar AutoClip Studio")]
[assembly: AssemblyVersion("1.3.0.0")]
class Setup : Form {
 static readonly string baseDir=AppDomain.CurrentDomain.BaseDirectory;
 static readonly string home=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"AutoClipStudio","1.3");
 static readonly string[] packs={"AutoClip.data","Programa.data","Nvidia.data"};
 static readonly string[] hashes={"DATAHASH","APPHASH","GPUHASH"};
 Label state; Button action; CheckBox desktop;ProgressBar bar;bool busy,finished;
 public Setup() {
  Text="AutoClip Studio  ·  Instalación";Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
  Font=new Font("Segoe UI",10);AutoScaleMode=AutoScaleMode.Dpi;ClientSize=new Size(570,346);
  BackColor=Color.FromArgb(17,21,30);ForeColor=Color.White;FormBorderStyle=FormBorderStyle.FixedDialog;
  MaximizeBox=false;StartPosition=FormStartPosition.CenterScreen;
  Controls.Add(new Label{Text="AUTOCLIP    /    WINDOWS  x64",ForeColor=Color.Aquamarine,Left=30,Top=24,Width=480,Height=24});
  Controls.Add(new Label{Text="AutoClip Studio 1.3",Font=new Font("Segoe UI",21,FontStyle.Bold),Left=26,Top=52,Width=510,Height=50});
  state=new Label{Text="Instalación local. Deja 4 GB libres. "+(File.Exists(Path.Combine(baseDir,"Nvidia.data"))?"Voz: NVIDIA":"Voz: CPU")+"\n"+home,Left=30,Top=112,Width=508,Height=76};
  desktop=new CheckBox{Left=30,Top=187,Width=490,Height=29,Text="Crear acceso directo en el escritorio",Checked=true};
  bar=new ProgressBar{Left=30,Top=235,Width=508,Height=8};
  action=new Button{Text="Instalar",BackColor=Color.Aquamarine,ForeColor=Color.FromArgb(10,29,32),FlatStyle=FlatStyle.Flat,Left=326,Top=270,Width=212,Height=44};
  Controls.AddRange(new Control[]{state,desktop,bar,action});
  FormClosing+=(s,e)=>{if(busy)e.Cancel=true;};action.Click+=Run;
  if(File.Exists(Path.Combine(home,"AutoClip.exe")))Ready("Esta versión ya está instalada.");
 }
 void Ready(string msg){finished=true;desktop.Visible=false;state.Text=msg;action.Text="Abrir AutoClip Studio";bar.Value=100;}
 void Notify(int i,string msg){BeginInvoke(new Action(()=>{bar.Value=i;state.Text=msg;}));}
 static void Install(string target,Action<int,string> notify){
  if(Directory.Exists(target))throw new IOException("La carpeta ya existe. Para conservar tus archivos elige una instalación limpia.");
  if(new DriveInfo(Path.GetPathRoot(target)).AvailableFreeSpace<4000000000L)throw new IOException("Necesitas al menos 4 GB libres.");
  string temp=target+"-tmp-"+Guid.NewGuid().ToString("N").Substring(0,8);
  Directory.CreateDirectory(temp);
  for(int j=0;j<packs.Length;j++){
   if(j==2 && !File.Exists(Path.Combine(baseDir,packs[j])))continue;
   notify(j==0?3:(j==1?91:96),"Comprobando "+packs[j]+"…");
   using(var reader=File.OpenRead(Path.Combine(baseDir,packs[j]))){
    using(var sha=SHA256.Create())if(BitConverter.ToString(sha.ComputeHash(reader)).Replace("-","")!=hashes[j])throw new InvalidDataException("El paquete no coincide con el instalador. Usa archivos de la misma versión.");
    reader.Position=0;
    using(var archive=new ZipArchive(reader,ZipArchiveMode.Read)){
     int k=0;long done=0;
     foreach(var entry in archive.Entries)done+=entry.Length;
     long bytes=0;
     foreach(var entry in archive.Entries){
      string file=Path.GetFullPath(Path.Combine(temp,entry.FullName));
      if(!file.StartsWith(temp+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))throw new InvalidDataException();
      Directory.CreateDirectory(Path.GetDirectoryName(file));
      using(var input=entry.Open())using(var output=new FileStream(file,FileMode.CreateNew,FileAccess.Write))input.CopyTo(output);
      bytes+=entry.Length;
      if(++k%30==0 || entry.Length>5000000)notify(j==0?8+(int)(80*bytes/done):(j==1?95:98),"Instalando componentes locales…\n"+k+" / "+archive.Entries.Count);
     }
    }
   }
  }
  if(!File.Exists(Path.Combine(temp,"AutoClip.exe"))||!File.Exists(Path.Combine(temp,@"runtime\pythonw.exe")))throw new InvalidDataException("Instalación incompleta.");
  Directory.Move(temp,target);
 }
 static void Link(string path){
  dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
  dynamic link=shell.CreateShortcut(Path.Combine(path,"AutoClip Studio 1.3.lnk"));
  link.TargetPath=Path.Combine(home,"AutoClip.exe");link.WorkingDirectory=home;link.IconLocation=link.TargetPath+",0";link.Save();
 }
 async void Run(object s,EventArgs e){
  try{
   if(finished){Process.Start(Path.Combine(home,"AutoClip.exe"));Close();return;}
   busy=true;action.Enabled=false;desktop.Enabled=false;
   await Task.Run(()=>Install(home,Notify));
   Ready("Instalación completa. Ya puedes abrir AutoClip Studio.");
   Link(Environment.GetFolderPath(Environment.SpecialFolder.Programs));
   if(desktop.Checked)Link(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory));
  }catch(Exception err){state.Text=(finished?"Aplicación instalada. Revisa el acceso directo. ":"")+err.Message;}
  finally{busy=false;action.Enabled=true;desktop.Enabled=true;}
 }
 [STAThread] static int Main(string[] args){
  if(args.Length==2 && args[0]=="--verify-install"){
   string path=Path.GetFullPath(args[1]);
   try{Install(path,(n,t)=>{});return 0;}catch(Exception e){File.WriteAllText(path+".log",e.ToString());return 1;}
  }
  Application.EnableVisualStyles();Application.Run(new Setup());return 0;
 }
}


