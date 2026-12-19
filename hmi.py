"""Desktop operator panel for the bounded production line."""
import tkinter as tk
from tkinter import ttk
from prod import ProductionLine


class Panel:
    def __init__(self, root):
        self.root = root
        root.title("Golden Pen | Operator panel")
        panel = ttk.Frame(root, padding=22)
        panel.pack()
        ttk.Label(panel, text="GOLDEN PEN    /    Work order  001", font=("Helvetica", 17, "bold")).pack(anchor="w")
        self.status = ttk.Label(panel, padding=(0, 14), font=("Helvetica", 13))
        self.status.pack(anchor="w")
        self.rows = ttk.Treeview(panel, columns=("part", "made", "reject", "ready"), show="headings", height=5)
        for key in self.rows["columns"]:
            self.rows.heading(key, text=key.title())
            self.rows.column(key, width=128, anchor="center")
        self.rows.pack()
        buttons = ttk.Frame(panel, padding=(0, 14))
        buttons.pack()
        for label, fn in [("Start", self.start), ("Stop", self.stop), ("Reset", self.reset), ("Jam / Clear", self.jam)]:
            ttk.Button(buttons, text=label, command=fn).pack(side="left", padx=4)
        self.stress = tk.BooleanVar()
        ttk.Checkbutton(panel, text="Increase part defect probability to 40%", variable=self.stress).pack(anchor="w")
        self.reset()
        self.loop()

    def reset(self):
        self.line = ProductionLine(golden=True)
        self.running = self.jammed = False
        self.stress.set(False)
        self.refresh()

    def start(self):
        self.running = len(self.line.shipped) < 50 and self.line.steps < 1000
        self.refresh()

    def stop(self):
        self.running = False
        self.refresh()

    def jam(self):
        self.jammed = not self.jammed
        self.refresh()

    def refresh(self):
        line = self.line
        mode = "Running" if self.running else "Stopped"
        if self.jammed:
            mode = "JAM"
        if line.steps >= 1000:
            mode = "Limit"
        if len(line.shipped) == 50:
            mode = "Complete"
        self.status.config(text=f"{mode}     •     Shipped {len(line.shipped)}/50     •     Final rejects {line.final.rejected}")
        self.rows.delete(*self.rows.get_children())
        for n, maker in line.makers.items():
            self.rows.insert("", "end", values=(n.title(), maker.processed, line.qc[n].rejected, len(line.bins[n])))

    def advance(self):
        if self.running and not self.jammed:
            for maker in self.line.makers.values():
                maker.defect_rate = .4 if self.stress.get() else .05
            self.line.step()
            if len(self.line.shipped) == 50 or self.line.steps >= 1000:
                self.running = False
            self.refresh()

    def loop(self):
        self.advance()
        self.root.after(450, self.loop)


if __name__ == "__main__":
    window = tk.Tk()
    Panel(window)
    window.mainloop()
