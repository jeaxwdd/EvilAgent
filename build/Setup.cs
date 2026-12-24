// Tek dosyalık kurucu: gömülü app.zip'i açar, uv ile Python'u kurar. Asıl kurulum ekranını setup.py açar.
// Gizli PowerShell çağırmaz: imzasız dosyada antivirüslerin en çok takıldığı davranış o.
using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;
using System.Windows.Forms;

[assembly: AssemblyTitle("Evil Agent Setup")]
[assembly: AssemblyProduct("Evil Agent")]
[assembly: AssemblyCompany("JeaxTech")]
[assembly: AssemblyCopyright("JeaxTech, jeaxwd")]
[assembly: AssemblyVersion("1.0.0.0")]

class Setup : Form
{
    const long Need = 15L << 30;
    static Dictionary<string, object> dict;
    static int lang;  // 0: İngilizce
    readonly Label status = new Label(), credit = new Label();
    readonly Panel track = new Panel();
    readonly string[] args;
    string root;
    Process child;
    volatile bool closing;

    [STAThread]
    static void Main(string[] args)
    {
        Application.EnableVisualStyles();
        bool first;
        using (new Mutex(true, "EvilAgentSetupExe", out first))
        {
            if (!first) return;  // ikinci tıklama: açık olan pencere sürüyor
            LoadText();
            try
            {
                if (Environment.OSVersion.Version.Build < 17763)
                    throw new Exception(T("e_windows"));
                Application.Run(new Setup(args));
            }
            catch (Exception e) { MessageBox.Show(Explain(e), T("window"), MessageBoxButtons.OK, MessageBoxIcon.Warning); }
        }
    }

    static ArrayList List(string key) { return (ArrayList)dict[key]; }

    static string T(string key, string x = "")
    {
        return ((string)((ArrayList)((Dictionary<string, object>)dict["text"])[key])[lang]).Replace("{x}", x);
    }

    static void LoadText()
    {
        using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("app.zip"))
        using (var zip = new ZipArchive(s))
        using (var r = new StreamReader(zip.GetEntry("app/web/i18n.json").Open(), Encoding.UTF8))
            dict = new JavaScriptSerializer().Deserialize<Dictionary<string, object>>(r.ReadToEnd());
    }

    static bool HasApp(string dir) { return File.Exists(Path.Combine(dir, "app", "setup.py")); }

    static string PickFolder(string[] args)
    {
        foreach (string a in args)
            if (a.StartsWith("/D=", StringComparison.OrdinalIgnoreCase)) return Path.GetFullPath(a.Substring(3));
        string here = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');
        if (HasApp(here)) return here;  // proje klasöründen açıldıysa ikinci kopya kurma
        string dir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Evil Agent");
        while (!HasApp(dir) && !Fits(dir))
        {
            using (var d = new FolderBrowserDialog())
            {
                d.Description = T("x_folder");
                if (d.ShowDialog() != DialogResult.OK) return null;
                dir = Path.Combine(d.SelectedPath, "Evil Agent");
            }
        }
        return dir;
    }

    static bool Fits(string dir)
    {
        if (dir.StartsWith(@"\\")) return false;  // ağ klasörü
        var d = new DriveInfo(Path.GetPathRoot(dir));
        return d.IsReady && d.AvailableFreeSpace >= Need && !d.DriveFormat.StartsWith("FAT");
    }

    Setup(string[] arguments)
    {
        args = arguments;
        AutoScaleDimensions = new SizeF(96, 96);
        AutoScaleMode = AutoScaleMode.Dpi;
        try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch (ArgumentException) { }  // ağ yolundan açılınca
        ClientSize = new Size(440, 330);
        FormBorderStyle = FormBorderStyle.FixedSingle;
        MaximizeBox = false;
        StartPosition = FormStartPosition.CenterScreen;
        BackColor = Color.FromArgb(31, 14, 40);
        ForeColor = Color.White;
        var pic = new PictureBox { Bounds = new Rectangle(160, 28, 120, 120), SizeMode = PictureBoxSizeMode.Zoom };
        using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("logo.png")) pic.Image = new Bitmap(s);
        Controls.Add(pic);
        Add(new Label { Text = "Evil Agent" }, 156, 44, 20f, FontStyle.Bold, Color.White);
        Add(status, 206, 40, 10f, FontStyle.Regular, Color.FromArgb(214, 196, 222));
        track.Bounds = new Rectangle(90, 254, 260, 4);
        track.BackColor = Color.FromArgb(66, 34, 82);
        var bar = new Panel { Bounds = new Rectangle(-70, 0, 70, 4), BackColor = Color.FromArgb(255, 208, 64) };
        track.Controls.Add(bar);
        Controls.Add(track);
        var tick = new System.Windows.Forms.Timer { Interval = 16, Enabled = true };
        tick.Tick += delegate { bar.Left = bar.Left > track.Width ? -bar.Width : bar.Left + 3; };
        Add(credit, 282, 28, 9f, FontStyle.Regular, Color.FromArgb(255, 208, 64));
        track.Visible = status.Visible = false;

        var box = new ComboBox { Bounds = new Rectangle(90, 210, 150, 30), DropDownStyle = ComboBoxStyle.DropDownList, Font = new Font("Segoe UI", 11f) };
        foreach (string n in List("names")) box.Items.Add(n);
        var go = new Button { Bounds = new Rectangle(250, 208, 100, 32), FlatStyle = FlatStyle.Flat, BackColor = Color.FromArgb(255, 208, 64), ForeColor = Color.FromArgb(42, 18, 20), Font = new Font("Segoe UI", 10f, FontStyle.Bold) };
        go.FlatAppearance.BorderSize = 0;
        box.SelectedIndexChanged += delegate
        {
            lang = box.SelectedIndex;
            Text = T("window");
            go.Text = T("next");
            box.AccessibleName = T("language");
            credit.Text = T("credit1", "JeaxTech") + "  |  " + T("credit2", "jeaxwd");
        };
        box.SelectedIndex = 0;
        go.Click += delegate
        {
            try { root = PickFolder(args); }
            catch (Exception e) { MessageBox.Show(this, Explain(e), T("window"), MessageBoxButtons.OK, MessageBoxIcon.Warning); return; }
            if (root == null) return;
            box.Visible = go.Visible = false;
            track.Visible = status.Visible = true;
            status.Text = T("x_files");
            new Thread(Work) { IsBackground = true }.Start();
        };
        Controls.Add(box);
        Controls.Add(go);
        AcceptButton = go;
        // /L=de: seçim ekranını atlar
        foreach (string a in args)
            if (a.StartsWith("/L=", StringComparison.OrdinalIgnoreCase) && List("langs").Contains(a.Substring(3)))
            {
                box.SelectedIndex = List("langs").IndexOf(a.Substring(3));
                Shown += delegate { go.PerformClick(); };
            }
        FormClosing += delegate { closing = true; StopChild(); };
    }

    void Add(Label l, int y, int h, float size, FontStyle style, Color color)
    {
        l.Bounds = new Rectangle(16, y, 408, h);
        l.TextAlign = ContentAlignment.MiddleCenter;
        l.Font = new Font("Segoe UI", size, style);
        l.ForeColor = color;
        Controls.Add(l);
    }

    void Work()
    {
        try
        {
            // Kurucu, içindeki uygulamanın yanında duruyorsa dosyalar zaten yerinde
            if (!string.Equals(root, AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\'), StringComparison.OrdinalIgnoreCase) || !HasApp(root))
                Extract();
            Directory.CreateDirectory(Path.Combine(root, "data"));
            File.WriteAllText(Path.Combine(root, @"data\setup-lang.txt"), (string)List("langs")[lang]);
            Bootstrap();
            Ui(Close);
        }
        catch (Exception e)
        {
            if (closing) return;
            Ui(delegate
            {
                MessageBox.Show(this, Explain(e) + "\n\n" + T("x_again"),
                    T("window"), MessageBoxButtons.OK, MessageBoxIcon.Warning);
                Close();
            });
        }
    }

    void Extract()
    {
        Directory.CreateDirectory(root);
        using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("app.zip"))
        using (var zip = new ZipArchive(s))
            foreach (var entry in zip.Entries)
            {
                string path = Path.Combine(root, entry.FullName.Replace('/', '\\'));
                Directory.CreateDirectory(Path.GetDirectoryName(path));
                entry.ExtractToFile(path, true);
            }
    }

    const string UvUrl = "https://github.com/astral-sh/uv/releases/download/0.14.0/uv-x86_64-pc-windows-msvc.zip";
    const string UvSha = "4599e5fcab7f4eb1c1524c2ead0a95f825971b5d32015cdc22477193b4b7e27f";

    // Kur.bat'ın kullandığı bootstrap.ps1 ile aynı işler
    void Bootstrap()
    {
        string rt = Path.Combine(root, "runtime"), uv = Path.Combine(rt, "uv.exe"), py = Path.Combine(rt, @"env\Scripts\python.exe");
        Directory.CreateDirectory(rt);
        if (!File.Exists(uv))
        {
            Say(T("x_tools"));
            FetchUv(uv);
        }
        // Klasör taşındıysa eski ortam çalışmaz
        if (!File.Exists(py) || Run(py, "-E -c \"import pypdf, tkinter\"", 0) != 0)
        {
            Say(T("x_python"));
            Uv(uv, "python install 3.12 --no-bin --no-registry");
            Uv(uv, "venv --clear --managed-python --python 3.12 \"" + Path.Combine(rt, "env") + "\"");
            Uv(uv, "pip install --python \"" + py + "\" pypdf==7.4.2");
        }
        if (closing) return;
        Say(T("x_open"));
        var info = Info(Path.Combine(rt, @"env\Scripts\pythonw.exe"), "-E \"" + Path.Combine(root, @"app\setup.py") + "\"" + (Array.IndexOf(args, "/U") >= 0 ? " --update" : ""), 0);
        info.RedirectStandardOutput = info.RedirectStandardError = false;
        info.StandardOutputEncoding = info.StandardErrorEncoding = null;  // yönlendirme yokken dolu kalırsa Start hata veriyor
        Process.Start(info);
        Thread.Sleep(2000);
    }

    void FetchUv(string uv)
    {
        ServicePointManager.SecurityProtocol |= SecurityProtocolType.Tls12;
        for (int i = 1; ; i++)
        {
            try
            {
                byte[] zip;
                using (var web = new WebClient())
                {
                    if (web.Proxy != null) web.Proxy.Credentials = CredentialCache.DefaultCredentials;
                    zip = web.DownloadData(UvUrl);
                }
                using (var sha = SHA256.Create())
                    if (BitConverter.ToString(sha.ComputeHash(zip)).Replace("-", "").ToLowerInvariant() != UvSha)
                        throw new IOException(T("e_badfile"));
                using (var z = new ZipArchive(new MemoryStream(zip)))
                    foreach (var e in z.Entries)
                        if (e.Name == "uv.exe") e.ExtractToFile(uv + ".tmp", true);
                File.Move(uv + ".tmp", uv);
                return;
            }
            catch (Exception)
            {
                if (i == 6 || closing) throw;
                Thread.Sleep(2000 * i);
            }
        }
    }

    void Uv(string uv, string args)
    {
        for (int i = 0; i < 4 && !closing; i++)
        {
            // Tek denemeler Windows sertifikalarıyla: HTTPS tarayan antivirüslerde gömülü olanlar yetmiyor
            if (Run(uv, args, i % 2) == 0) return;
            Thread.Sleep(3000 * (i + 1));
        }
        throw new Exception(T("e_python") + "\n" + lastError);
    }

    string lastError = "";

    ProcessStartInfo Info(string exe, string args, int systemCerts)
    {
        var info = new ProcessStartInfo(exe, args);
        info.UseShellExecute = false;
        info.CreateNoWindow = true;
        info.RedirectStandardOutput = info.RedirectStandardError = true;
        info.StandardOutputEncoding = info.StandardErrorEncoding = Encoding.UTF8;
        info.WorkingDirectory = root;
        var env = info.EnvironmentVariables;
        string rt = Path.Combine(root, "runtime");
        env["UV_CACHE_DIR"] = Path.Combine(rt, "uv-cache");
        env["UV_PYTHON_INSTALL_DIR"] = Path.Combine(rt, "python");
        env["UV_LINK_MODE"] = "copy";
        env["UV_NO_CONFIG"] = "1";
        env["UV_SYSTEM_CERTS"] = systemCerts.ToString();
        foreach (string k in new[] { "PYTHONHOME", "PYTHONPATH", "VIRTUAL_ENV", "PSModulePath" }) env.Remove(k);
        return info;
    }

    int Run(string exe, string args, int systemCerts)
    {
        var err = new StringBuilder();
        using (var p = new Process { StartInfo = Info(exe, args, systemCerts) })
        {
            p.OutputDataReceived += delegate { };
            p.ErrorDataReceived += delegate(object o, DataReceivedEventArgs e) { if (!string.IsNullOrWhiteSpace(e.Data)) lock (err) err.AppendLine(e.Data); };
            p.Start();
            child = p;
            p.BeginOutputReadLine();
            p.BeginErrorReadLine();
            p.WaitForExit();
            child = null;
            if (p.ExitCode != 0)
            {
                lastError = err.ToString().Trim();
                File.AppendAllText(Path.Combine(root, @"runtime\bootstrap.log"), args + "\r\n" + lastError + "\r\n");
                if (lastError.Length > 400) lastError = "..." + lastError.Substring(lastError.Length - 400);
            }
            return p.ExitCode;
        }
    }

    void Say(string text) { Ui(delegate { status.Text = text; }); }

    static string Explain(Exception e)
    {
        var win = e as System.ComponentModel.Win32Exception;
        int code = win != null ? win.NativeErrorCode : e.HResult & 0xFFFF;
        if (code == 225 || code == 226)
            return T("e_av");
        if (code == 1260 || code == 4551)
            return T("e_policy");
        if (e is UnauthorizedAccessException) return T("e_write");
        if (e is IOException && (code == 32 || code == 33)) return T("e_locked");
        if (e is IOException && (code == 112 || code == 39)) return T("e_disk");
        var web = e as WebException;
        if (web != null && web.Status == WebExceptionStatus.TrustFailure)
            return T("e_cert");
        if (web != null) return T("e_net", "github.com") + "\n(" + e.Message + ")";
        return e.Message;
    }

    void StopChild()
    {
        var p = child;
        if (p == null) return;
        try
        {
            var k = new ProcessStartInfo(Path.Combine(Environment.SystemDirectory, "taskkill.exe"), "/T /F /PID " + p.Id);
            k.CreateNoWindow = true;
            k.UseShellExecute = false;
            Process.Start(k);
        }
        catch (InvalidOperationException) { }
    }

    void Ui(MethodInvoker m)
    {
        try { BeginInvoke(m); } catch (InvalidOperationException) { }  // pencere bu arada kapandı
    }
}
