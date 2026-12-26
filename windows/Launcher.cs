using System;
using System.Windows.Forms;
using System.Diagnostics;
using System.IO;
using System.Reflection;
[assembly: AssemblyTitle("AutoClip Studio")]
[assembly: AssemblyVersion("1.4.0.0")]
class Launcher {
 [STAThread] static int Main(string[] args) {
  try {
   string root=AppDomain.CurrentDomain.BaseDirectory;
   string exe=Path.Combine(root,@"runtime\pythonw.exe"), main=Path.Combine(root,@"app\inicio.pyw");
   if(!File.Exists(exe) && File.Exists(Path.Combine(root,"inicio.pyw"))) {
    exe=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),@"Python312\pythonw.exe");
    main=Path.Combine(root,"inicio.pyw");
   }
   if(!File.Exists(exe)||!File.Exists(main))throw new Exception("Faltan componentes. Usa el instalador completo.");
   bool test=args.Length==1 && args[0]=="--self-test";
   var start=new ProcessStartInfo(exe,(File.Exists(Path.Combine(root,@"runtime\pythonw.exe"))?"-s ":"")+"-B -X utf8 \""+main+"\""+(test?" --self-test":""));
   start.UseShellExecute=false;start.EnvironmentVariables["PYTHONDONTWRITEBYTECODE"]="1";start.CreateNoWindow=true;start.WorkingDirectory=Path.GetDirectoryName(main);
   var child=Process.Start(start);
   if(test){child.WaitForExit();return child.ExitCode;}
   return 0;
  } catch(Exception e){MessageBox.Show(e.Message,"AutoClip Studio",MessageBoxButtons.OK,MessageBoxIcon.Error);return 1;}
 }
}


