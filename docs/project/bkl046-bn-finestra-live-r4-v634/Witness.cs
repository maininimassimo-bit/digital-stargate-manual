using System;
using System.Drawing;
using System.IO;
using System.Windows.Forms;

internal sealed class Witness : Form {
    protected override bool ShowWithoutActivation { get { return true; } }

    private Witness(string marker) {
        Text = "BKL046 v634 R4 - Finestra testimone";
        ClientSize = new Size(850, 150);
        var box = new TextBox { Multiline = true, ReadOnly = true, WordWrap = true, Dock = DockStyle.Fill,
                                Text = marker, AccessibleName = "Terminale testimone" };
        Controls.Add(box);
        var deadline = new Timer { Interval = 240000 };
        deadline.Tick += delegate { deadline.Stop(); Close(); };
        Shown += delegate { deadline.Start(); };
    }

    [STAThread]
    private static void Main(string[] args) {
        Application.EnableVisualStyles();
        Application.Run(new Witness(File.ReadAllText(args[0])));
    }
}