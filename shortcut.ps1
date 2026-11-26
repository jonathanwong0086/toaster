param([Parameter(Mandatory)][string]$Target, [string]$Arguments = "", [string]$Icon = "",
      [string]$Aumid = "Toaster", [string]$Name = "Toaster")
$ErrorActionPreference = "Stop"
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
[ComImport, Guid("000214F9-0000-0000-C000-000000000046"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IShellLinkW {
  void GetPath(IntPtr a, int b, IntPtr c, int d); void GetIDList(out IntPtr p); void SetIDList(IntPtr p);
  void GetDescription(IntPtr a, int b); void SetDescription([MarshalAs(UnmanagedType.LPWStr)] string s);
  void GetWorkingDirectory(IntPtr a, int b); void SetWorkingDirectory([MarshalAs(UnmanagedType.LPWStr)] string s);
  void GetArguments(IntPtr a, int b); void SetArguments([MarshalAs(UnmanagedType.LPWStr)] string s);
  void GetHotkey(out short h); void SetHotkey(short h); void GetShowCmd(out int c); void SetShowCmd(int c);
  void GetIconLocation(IntPtr a, int b, out int c); void SetIconLocation([MarshalAs(UnmanagedType.LPWStr)] string s, int i);
  void SetRelativePath([MarshalAs(UnmanagedType.LPWStr)] string s, int r); void Resolve(IntPtr h, int f);
  void SetPath([MarshalAs(UnmanagedType.LPWStr)] string s);
}
[ComImport, Guid("886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IPropertyStore {
  void GetCount(out uint c); void GetAt(uint i, out PropKey k); void GetValue(ref PropKey k, IntPtr v);
  void SetValue(ref PropKey k, PropVariant v); void Commit();
}
[ComImport, Guid("0000010b-0000-0000-C000-000000000046"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IPersistFile {
  void GetClassID(out Guid g); [PreserveSig] int IsDirty();
  void Load([MarshalAs(UnmanagedType.LPWStr)] string f, int m);
  void Save([MarshalAs(UnmanagedType.LPWStr)] string f, bool r);
}
[StructLayout(LayoutKind.Sequential, Pack = 4)]
public struct PropKey { public Guid fmtid; public uint pid; }
[StructLayout(LayoutKind.Sequential)]
public class PropVariant { public ushort vt; ushort r1, r2, r3; public IntPtr p; IntPtr p2; }
[ComImport, Guid("00021401-0000-0000-C000-000000000046")] class CShellLink {}
public static class Lnk {
  public static void Create(string path, string target, string args, string icon, string aumid) {
    var link = (IShellLinkW)new CShellLink();
    link.SetPath(target);
    link.SetArguments(args);
    link.SetWorkingDirectory(System.IO.Path.GetDirectoryName(target));
    if (icon.Length > 0) link.SetIconLocation(icon, 0);
    var key = new PropKey { fmtid = new Guid("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3"), pid = 5 };
    var pv = new PropVariant { vt = 31, p = Marshal.StringToCoTaskMemUni(aumid) };
    var store = (IPropertyStore)link;
    store.SetValue(ref key, pv);
    store.Commit();
    ((IPersistFile)link).Save(path, true);
    Marshal.FreeCoTaskMem(pv.p);
  }
}
"@
$dir = [Environment]::GetFolderPath("Programs")
[Lnk]::Create((Join-Path $dir "$Name.lnk"), $Target, $Arguments, $Icon, $Aumid)
