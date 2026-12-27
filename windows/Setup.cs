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
[assembly: AssemblyVersion("1.4.0.0")]
class Setup : Form {
 static readonly string baseDir=AppDomain.CurrentDomain.BaseDirectory;
 static readonly string home=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"AutoClipStudio","1.4");
 static readonly string[] packs={"AutoClip.data","Programa.data","Nvidia.data"};
 static readonly string[] hashes={"DATAHASH","APPHASH","GPUHASH"};
 Label state; Button action; CheckBox desktop;ProgressBar bar;bool busy,finished;

 Label headline,caption,step;
 Color mint=Color.FromArgb(117,234,203);
 Label TextAt(string text,int x,int y,int width,int h,int size,Color color,bool bold){
    Label label=new Label{Text=text,Left=x,Top=y,Width=width,Height=h,Font=new Font("Segoe UI",size,bold?FontStyle.Bold:FontStyle.Regular),ForeColor=color,BackColor=Color.Transparent};
    Controls.Add(label);return label;
 }
 public Setup():this(false){}
 public Setup(bool remove){
  Text="AutoClip Studio   /   Asistente de instalación";Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
  Font=new Font("Segoe UI",10);AutoScaleDimensions=new SizeF(96,96);AutoScaleMode=AutoScaleMode.Dpi;
  ClientSize=new Size(874,474);
  BackColor=Color.FromArgb(14,19,28);ForeColor=Color.White;FormBorderStyle=FormBorderStyle.FixedDialog;
  MaximizeBox=false;StartPosition=FormStartPosition.CenterScreen;
  Color grey=Color.FromArgb(179,193,216);
  TextAt("AUTOCLIP    /    STUDIO                                          1.4",27,28,406,28,11,mint,true);
  var resource=Assembly.GetExecutingAssembly().GetManifestResourceStream("studio.png");
  if(resource!=null){
    using(resource)using(var image=Image.FromStream(resource)){
        Controls.Add(new PictureBox{Image=new Bitmap(image),SizeMode=PictureBoxSizeMode.Zoom,Left=25,Top=78,Width=403,Height=262});
    }
  }
  TextAt("De la grabación al montaje",26,359,412,36,16,Color.White,true);
  TextAt("Corta, subtitula y dobla tus vídeos desde una sola ventana. Los archivos se procesan en tu PC.",27,399,400,65,10,grey,false);
  Controls.Add(new Panel{BackColor=Color.FromArgb(43,56,77),Left=451,Top=27,Width=1,Height=420});
  step=TextAt("01    /    PREPARACIÓN",480,32,362,24,10,mint,true);
  headline=TextAt("Te damos la bienvenida",478,73,386,49,19,Color.White,true);
  caption=TextAt("Windows de 64 bits   ·   4 GB libres\n"+(File.Exists(Path.Combine(baseDir,"Nvidia.data"))?"Transcripción con NVIDIA":"Transcripción local con CPU"),481,135,362,61,11,grey,false);
  state=TextAt("Carpeta de instalación\n"+home,481,211,356,88,10,Color.White,false);
  desktop=new CheckBox{Left=481,Top=302,Width=367,Height=32,Text="Crear acceso directo en el escritorio",Checked=true};
  bar=new ProgressBar{Left=482,Top=350,Width=353,Height=7,Visible=false};
  action=new Button{Text="Instalar AutoClip Studio",BackColor=mint,ForeColor=Color.FromArgb(10,29,32),FlatStyle=FlatStyle.Flat,Left=481,Top=383,Width=353,Height=50,Font=new Font("Segoe UI",11,FontStyle.Bold),Cursor=Cursors.Hand};
  action.FlatAppearance.BorderSize=0;
  Controls.AddRange(new Control[]{desktop,bar,action});
  FormClosing+=(s,e)=>{if(busy)e.Cancel=true;};action.Click+=Run;
  if(remove) RemovalPage();
  else if(File.Exists(Path.Combine(home,"AutoClip.exe"))){
    if(Maintenance.Registered(home) && File.Exists(Path.Combine(home,Maintenance.name)) && File.Exists(Shortcut(Environment.SpecialFolder.Programs)))
        Ready("Esta versión ya está instalada.");
    else {
        headline.Text="Reparar instalación";
        state.Text="Restablece el registro de Windows y los accesos directos. Se conservarán tus proyectos y ajustes.";
        action.Text="Reparar registro";
    }
  }
 }
 void RemovalPage(){
   Text="Desinstalar AutoClip Studio 1.4";
   step.Text="01    /    DESINSTALACIÓN";
   headline.Text="¿Quitar AutoClip 1.4?";
   caption.Text="Cierra el editor antes de continuar. Tus clips, proyectos y plantillas se conservarán.";
   state.Text="Puedes borrar los ajustes y registros locales. El historial de exportaciones se comparte con versiones anteriores.";
   desktop.Text="Borrar ajustes, historial y registro de errores";desktop.Checked=false;
   action.Click-=Run;action.Click+=RemoveApp;
   action.Text="Desinstalar AutoClip 1.4";action.BackColor=Color.LightSalmon;
   var cancel=new Button{Left=481,Top=383,Width=96,Height=50,Text="Cancelar",FlatStyle=FlatStyle.Flat};
   cancel.Click+=(s,e)=>Close(); Controls.Add(cancel); CancelButton=cancel;
   action.Left=590;action.Width=246;
 }
 void Goodbye(bool clear,int kept){
   bar.Visible=false;desktop.Visible=false;
   step.Text="03    /    HASTA PRONTO";
   headline.Text="Gracias por crear";
   caption.Text="AutoClip Studio 1.4 se desinstaló. Tus clips, proyectos y plantillas siguen en su lugar.";
   state.Text=clear?"Se borraron los ajustes, el historial y el registro de errores.":"Conservamos tus ajustes e historial para la próxima vez.";
   if(kept>0)state.Text+=" Se conservaron archivos modificados.";
   action.Click-=RemoveApp;action.Click+=(s,e)=>Close();
   action.Left=481;action.Width=353;action.BackColor=mint;action.Text="Finalizar";
   ((Button)CancelButton).Visible=false;finished=true;
 }
 async void RemoveApp(object sender,EventArgs args){
   bool clear=desktop.Checked;
   try{
     busy=true;desktop.Enabled=false;action.Enabled=false;((Button)CancelButton).Enabled=false;
     step.Text="02    /    DESINSTALACIÓN";headline.Text="Quitando AutoClip";
     state.Text="Comprobando los archivos instalados…";bar.Visible=true;
     int kept=await Task.Run(()=>Maintenance.Remove(home,clear,Notify));
     Goodbye(clear,kept);
     try{Maintenance.Unregister(home);}catch{state.Text+=" Revisa los accesos directos.";}
   }catch(Exception){
     headline.Text="No se pudo terminar";state.Text="Cierra AutoClip y los archivos en uso. Comprueba los permisos de la carpeta antes de reintentar.";
     action.Text="Reintentar";desktop.Enabled=true;((Button)CancelButton).Enabled=true;
   }finally{busy=false;action.Enabled=true;}
 }
 void Ready(string msg){
   finished=true;desktop.Visible=false;state.Text=msg;action.Text="Abrir AutoClip Studio";bar.Value=100;
   step.Text="03    /    TODO LISTO";headline.Text="Tu editor está listo";
   caption.Text="Importa un vídeo y selecciona el intervalo en Edición. Pulsa Reproducir para comenzar.";
 }
 void Notify(int i,string msg){BeginInvoke(new Action(()=>{if(!busy||finished)return;bar.Value=i;state.Text=msg;action.Text=(CancelButton==null?"Instalando   ":"Desinstalando   ")+i+" %";}));}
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
  File.Copy(Application.ExecutablePath,Path.Combine(temp,Maintenance.name));
  Directory.Move(temp,target);
 }
 static string Shortcut(Environment.SpecialFolder folder){
  return Path.Combine(Environment.GetFolderPath(folder),"AutoClip Studio 1.4.lnk");
 }
 static void Link(Environment.SpecialFolder folder){
  string path=Shortcut(folder);
  string target=Path.Combine(home,"AutoClip.exe");
  dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
  dynamic link=shell.CreateShortcut(path);
  link.TargetPath=target;
  link.WorkingDirectory=home;
  link.IconLocation=target+",0";
  link.Save();
  if(!File.Exists(path)||!String.Equals((string)shell.CreateShortcut(path).TargetPath,target,StringComparison.OrdinalIgnoreCase))
    throw new IOException("No se pudo comprobar el acceso directo en "+path);
 }
 static void Complete(bool desktop){
  Maintenance.Register(home);
  Link(Environment.SpecialFolder.Programs);
  if(desktop)Link(Environment.SpecialFolder.DesktopDirectory);
 }
 static void ExtractIfNeeded(Action<int,string> notify){
  if(!File.Exists(Path.Combine(home,"AutoClip.exe")))Install(home,notify);
 }
 async void Run(object s,EventArgs e){
  try{
   if(finished){Process.Start(Path.Combine(home,"AutoClip.exe"));Close();return;}
   step.Text="02    /    INSTALACIÓN";headline.Text="Preparando tu editor";bar.Visible=true;busy=true;action.Enabled=false;desktop.Enabled=false;
   await Task.Run(()=>ExtractIfNeeded(Notify));
   state.Text="Registrando AutoClip en Windows…";
   Complete(desktop.Checked);
   Ready("Instalación completa. Ya puedes abrir AutoClip Studio.");

  }catch(Exception err){if(!finished){headline.Text="Revisa la instalación";action.Text="Reintentar";}state.Text=(finished?"Aplicación instalada. Revisa el acceso directo. ":"")+err.Message;}
  finally{busy=false;action.Enabled=true;desktop.Enabled=true;}
 }
 [STAThread] static int Main(string[] args){
  if(args.Length==1 && args[0]=="--install"){
    try {ExtractIfNeeded((n,t)=>{});Complete(true);return 0;}
    catch(Exception err){Console.Error.WriteLine(err.Message);return 1;}
  }
  if(args.Length==2 && args[0]=="--verify-install"){
   string path=Path.GetFullPath(args[1]);
   if(String.Equals(path.TrimEnd(Path.DirectorySeparatorChar),home,StringComparison.OrdinalIgnoreCase))return 2;
   try{Install(path,(n,t)=>{});return 0;}catch(Exception e){File.WriteAllText(path+".log",e.ToString());return 1;}
  }
  Application.EnableVisualStyles();
  if(args.Length==1 && args[0]=="--confirm-remove"){Application.Run(new Setup(true));return 0;}
  if(Path.GetFileName(Application.ExecutablePath)==Maintenance.name || (args.Length==1 && args[0]=="--uninstall")){
    try{Maintenance.Launch(home);return 0;}catch(Exception e){MessageBox.Show(e.Message);return 1;}
  }
  Application.Run(new Setup());return 0;
 }
}


