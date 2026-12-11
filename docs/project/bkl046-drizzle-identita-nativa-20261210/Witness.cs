using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Forms;

internal sealed class Witness : Form
{
    [DllImport("kernel32.dll")]
    private static extern uint GetCurrentThreadId();

    protected override bool ShowWithoutActivation { get { return true; } }

    private Witness(string marker)
    {
        Text = "BKL046 Drizzle - Testimone console";
        ClientSize = new Size(850, 150);
        Controls.Add(new TextBox {
            Multiline = true, ReadOnly = true, WordWrap = true, Dock = DockStyle.Fill,
            Text = marker, AccessibleName = "Terminale testimone"
        });
        var deadline = new System.Windows.Forms.Timer { Interval = 45000 };
        deadline.Tick += delegate { deadline.Stop(); Close(); };
        Shown += delegate {
            deadline.Start();
            ReportIdentity();
            new Thread(ReadCommands) { IsBackground = true }.Start();
        };
    }

    private void ReadCommands()
    {
        for (string line; (line = Console.ReadLine()) != null;)
        {
            if (line == "inspect")
                BeginInvoke((Action)ReportIdentity);
            if (line == "stop")
                break;
        }
        BeginInvoke((Action)Close);
    }

    private void ReportIdentity()
    {
        using (var process = Process.GetCurrentProcess())
        {
            Console.WriteLine("{0}|{1}|{2}|{3}|{4}", Handle.ToInt64(), process.Id, process.SessionId,
                              process.StartTime.ToUniversalTime().ToFileTimeUtc(), GetCurrentThreadId());
            Console.Out.Flush();
        }
    }

    [STAThread]
    private static void Main(string[] args)
    {
        if (args.Length != 1)
            throw new ArgumentException("Expected one test marker path");
        Application.EnableVisualStyles();
        Application.Run(new Witness(File.ReadAllText(args[0])));
    }
}
