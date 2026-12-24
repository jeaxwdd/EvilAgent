# Ekrandaki tıklanabilir öğeleri gerçek koordinatlarıyla listeler: Windows arayüz ağacı + yazı tanıma.
# Girdi: satır başına bir ekran görüntüsü yolu. Çıktı: satır başına bir JSON.
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object Text.UTF8Encoding $false
$in = New-Object IO.StreamReader ([Console]::OpenStandardInput()), (New-Object Text.UTF8Encoding $false)
Add-Type -ReferencedAssemblies UIAutomationClient, UIAutomationTypes, WindowsBase -TypeDefinition @'
using System; using System.Collections.Generic; using System.Diagnostics; using System.Runtime.InteropServices; using System.Text;
using System.Threading; using System.Windows.Automation;
public class Item { public string kind, name, window; public int x, y; }
public static class Scan {
  [StructLayout(LayoutKind.Sequential)] struct P { public int x, y; }
  [StructLayout(LayoutKind.Sequential)] struct R { public int l, t, r, b; }
  delegate bool Each(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] static extern bool EnumWindows(Each f, IntPtr l);
  [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
  [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h, out R r);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetClassName(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] static extern IntPtr WindowFromPoint(P p);
  [DllImport("user32.dll")] static extern IntPtr GetAncestor(IntPtr h, uint f);
  [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr c);
  [DllImport("user32.dll")] static extern int GetSystemMetrics(int i);
  [DllImport("user32.dll")] static extern uint GetDpiForWindow(IntPtr h);
  public static int[] Screen(double wide, double high) {   // görüntünün kapsadığı alan, gerçek piksel: bütün ekranlar ya da yalnızca birincisi
    var old = SetThreadDpiAwarenessContext(new IntPtr(-4));
    try {
      var all = new[] { GetSystemMetrics(76), GetSystemMetrics(77), GetSystemMetrics(78), GetSystemMetrics(79) }; var one = new[] { 0, 0, GetSystemMetrics(0), GetSystemMetrics(1) };
      return high > 0 && Math.Abs(wide / high - (double)one[2] / one[3]) + .01 < Math.Abs(wide / high - (double)all[2] / all[3]) ? one : all;
    } finally { SetThreadDpiAwarenessContext(old); }
  }
  static string Text(IntPtr h, bool cls) { var s = new StringBuilder(300); if (cls) GetClassName(h, s, 300); else GetWindowText(h, s, 300); return s.ToString(); }

  // Tarayıcı balonu ("Sayfalar geri yüklensin mi?") ayrı bir pencere ama sahibinin parçası. İletişim kutusunun sınıfı farklıdır, kendi adıyla kalır.
  static IntPtr Owner(IntPtr h) { var o = GetAncestor(h, 3); return o != IntPtr.Zero && Text(o, false) != "" && Text(o, true) == Text(h, true) ? o : h; }
  static string Title(IntPtr h) { h = Owner(h); string cls = Text(h, true); return cls == "Shell_TrayWnd" ? "taskbar" : cls == "Progman" || cls == "WorkerW" ? "desktop" : Text(h, false); }
  public static string At(int x, int y) {   // yazının ait olduğu pencere
    var old = SetThreadDpiAwarenessContext(new IntPtr(-4));
    try { return Title(GetAncestor(WindowFromPoint(new P { x = x, y = y }), 2)); } finally { SetThreadDpiAwarenessContext(old); }
  }
  static void One(IntPtr h, string title, List<Item> all, bool front) {
    var types = new List<Condition>();
    foreach (var t in new[] { ControlType.Button, ControlType.Edit, ControlType.CheckBox, ControlType.RadioButton, ControlType.ComboBox, ControlType.ListItem,
      ControlType.MenuItem, ControlType.TabItem, ControlType.TreeItem, ControlType.Hyperlink, ControlType.Document, ControlType.SplitButton, ControlType.Slider, ControlType.DataItem, ControlType.Group, front ? ControlType.Text : ControlType.Button })
      types.Add(new PropertyCondition(AutomationElement.ControlTypeProperty, t));
    var c = new CacheRequest(); c.AutomationElementMode = AutomationElementMode.None;
    c.Add(AutomationElement.NameProperty); c.Add(AutomationElement.ControlTypeProperty); c.Add(AutomationElement.BoundingRectangleProperty); c.Add(AutomationElement.IsPasswordProperty); c.Add(TogglePattern.ToggleStateProperty); c.Add(ValuePattern.ValueProperty);
    var root = AutomationElement.FromHandle(h); AutomationElementCollection found;
    using (c.Activate()) found = root.FindAll(TreeScope.Descendants,
      new AndCondition(new PropertyCondition(AutomationElement.IsOffscreenProperty, false), new OrCondition(types.ToArray())));
    int n = 0, texts = 0; var icon = System.Windows.Rect.Empty; double most = GetDpiForWindow(h) * .8;   // ölçek büyüdükçe simge de büyür
    foreach (AutomationElement e in found) {
      var r = e.Cached.BoundingRectangle; if (r.IsEmpty || r.Width < 4 || r.Height < 4) continue;
      bool label = false;
      if (e.Cached.ControlType == ControlType.Group) {   // adsız küçük kutu: içindeki görünmez yazı simgenin adıdır (Discord'un sol sütunu)
        icon = (e.Cached.Name ?? "") == "" && r.Width >= 16 && r.Height >= 16 && r.Width <= most && r.Height <= most ? r : System.Windows.Rect.Empty; continue;
      }
      if (e.Cached.ControlType == ControlType.Text && !icon.IsEmpty && icon.Contains(r.TopLeft) && r.Right > icon.Right) { r = icon; label = true; }   // yazı kutudan taşıyor: yazının ortası başka yere denk gelir
      var p = new P { x = (int)(r.X + r.Width / 2), y = (int)(r.Y + r.Height / 2) };
      if (GetAncestor(WindowFromPoint(p), 2) != h) continue;   // başka pencerenin altında kalmış
      string kind = e.Cached.ControlType.ProgrammaticName.Replace("ControlType.", "").ToLowerInvariant(); if (label) kind = "button"; string name = (e.Cached.Name ?? "").Trim();
      if (e.Cached.IsPassword) kind = "password field";
      else if (name == "" && kind != "edit" && kind != "document" && kind != "combobox") continue;
      if (kind == "text" && (name.Length < 2 && !char.IsLetterOrDigit(name[0]) || ++texts > 40)) continue;
      object on = kind == "checkbox" ? e.GetCachedPropertyValue(TogglePattern.ToggleStateProperty, true) : null, val = kind == "edit" || kind == "combobox" ? e.GetCachedPropertyValue(ValuePattern.ValueProperty, true) : null;
      if (on is ToggleState) name += (ToggleState)on == ToggleState.On ? " (checked)" : " (not checked)";
      if (val is string) name += (string)val == "" ? " (empty)" : " (contains: " + ((string)val).Substring(0, Math.Min(60, ((string)val).Length)) + ")";
      lock (all) all.Add(new Item { kind = kind == "edit" ? "text field" : kind, name = name, window = title, x = p.x, y = p.y });
      if (++n >= 400) return;
    }
  }

  public static Item[] Run(int ms) {
    SetThreadDpiAwarenessContext(new IntPtr(-4));
    var wins = new List<IntPtr>(); var all = new List<Item>(); var clock = Stopwatch.StartNew();
    EnumWindows((h, l) => { R r; if (IsWindowVisible(h) && !IsIconic(h) && GetWindowRect(h, out r) && r.r - r.l > 60 && r.b - r.t > 20) wins.Add(h); return true; }, IntPtr.Zero);
    int seen = 0; var first = IntPtr.Zero;
    foreach (var h in wins) {
      string title = Title(h);
      if (title == "" || title == "Evil Agent" || title.StartsWith("DeskDive")) continue;
      if (title != "taskbar" && title != "desktop") { if (first == IntPtr.Zero) first = Owner(h); if (Owner(h) != first && ++seen > 4) continue; }
      bool front = Owner(h) == first;
      int left = ms - (int)clock.ElapsedMilliseconds; if (left < 50) break;
      var th = new Thread(() => { SetThreadDpiAwarenessContext(new IntPtr(-4)); try { One(h, title, all, front); } catch { } }) { IsBackground = true };   // donmuş pencere bizi bekletmesin
      th.SetApartmentState(ApartmentState.MTA); th.Start(); th.Join(Math.Min(left, 1500));
    }
    lock (all) return all.ToArray();
  }
}
'@
$ocr = $null
try {
  Add-Type -AssemblyName System.Runtime.WindowsRuntime
  $null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime], [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime], [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics, ContentType = WindowsRuntime]
  $as = [WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' } | Select-Object -First 1
  function Wait-Op($op, $type) { $t = $as.MakeGenericMethod($type).Invoke($null, @($op)); $null = $t.Wait(5000); $t.Result }
  $ocr = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
} catch { }
function Start-Ocr($path) {   # yazı tanıma arka planda sürerken arayüz ağacı okunur
  $file = Wait-Op ([Windows.Storage.StorageFile]::GetFileFromPathAsync($path)) ([Windows.Storage.StorageFile])
  $stream = Wait-Op ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
  try {
    $dec = Wait-Op ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $script:wide = $dec.PixelWidth; $script:high = $dec.PixelHeight
    $bmp = Wait-Op ($dec.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $as.MakeGenericMethod([Windows.Media.Ocr.OcrResult]).Invoke($null, @($ocr.RecognizeAsync($bmp)))
  } finally { $stream.Dispose() }
}
function Read-Words($task, $s) {
  $fx = $s[2] / $wide; $fy = $s[3] / $high   # çok geniş ekranda görüntü küçültülmüş gelir
  $null = $task.Wait(5000)
  foreach ($line in $task.Result.Lines) {
    foreach ($w in $line.Words) { , @($w.Text, $w.BoundingRect.X, $w.BoundingRect.Y, $w.BoundingRect.Width, $w.BoundingRect.Height, [Scan]::At([int]($s[0] + ($w.BoundingRect.X + 4) * $fx), [int]($s[1] + ($w.BoundingRect.Y + 4) * $fy))) }
    , @("`n", 0, 0, 0, 0, "")
  }
}
while ($null -ne ($path = $in.ReadLine())) {
  $out = @{ items = @(); words = @() }; $task = $null; $wide = 0; $high = 0
  if ($ocr -and $path) { try { $task = Start-Ocr $path } catch { $out.ocr = "$_" } }
  $out.screen = @([Scan]::Screen($wide, $high))
  try { $out.items = @([Scan]::Run(3000)) } catch { $out.error = "$_" }
  if ($task) { try { $out.words = @(Read-Words $task $out.screen) } catch { $out.ocr = "$_" } }
  [Console]::Out.WriteLine((ConvertTo-Json $out -Depth 4 -Compress))
}
