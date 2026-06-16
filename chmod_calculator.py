#!/usr/bin/env python3
# -*- coding: utf-8 -*-

try:
    import tkinter as tk
    from tkinter import messagebox
except ImportError:
    import Tkinter as tk
    import tkMessageBox as messagebox


PERMISSION_BITS = (
    ("owner", "所有者", (("r", "读", 4), ("w", "写", 2), ("x", "执行", 1))),
    ("group", "用户组", (("r", "读", 4), ("w", "写", 2), ("x", "执行", 1))),
    ("other", "其他人", (("r", "读", 4), ("w", "写", 2), ("x", "执行", 1))),
)

PRESETS = (
    ("000", "无权限"),
    ("600", "私有文件"),
    ("644", "常见文件"),
    ("660", "组内读写"),
    ("700", "私有目录/脚本"),
    ("755", "常见目录/程序"),
    ("775", "组内可写目录"),
    ("777", "完全开放"),
    ("4755", "setuid 程序"),
    ("1777", "临时目录"),
)


def parse_octal_mode(value):
    text = value.strip()
    if text.startswith("0"):
        text = text.lstrip("0") or "0"
    if len(text) not in (1, 2, 3, 4):
        raise ValueError("八进制权限必须是 1 到 4 位数字，例如 755 或 4755。")
    for char in text:
        if char not in "01234567":
            raise ValueError("八进制权限只能包含 0 到 7。")
    number = int(text, 8)
    if number > 0o7777:
        raise ValueError("权限值不能大于 7777。")
    return number


def parse_symbolic_mode(value):
    text = value.strip()
    if len(text) == 10 and text[0] in "-dclpsb":
        text = text[1:]
    if len(text) != 9:
        raise ValueError("符号权限必须是 9 位，例如 rwxr-xr-x。")

    mode = 0
    special = 0
    groups = (text[0:3], text[3:6], text[6:9])
    shifts = (6, 3, 0)
    for group_index, group_text in enumerate(groups):
        value = 0
        if group_text[0] == "r":
            value += 4
        elif group_text[0] != "-":
            raise ValueError("读权限位置只能是 r 或 -。")

        if group_text[1] == "w":
            value += 2
        elif group_text[1] != "-":
            raise ValueError("写权限位置只能是 w 或 -。")

        exec_char = group_text[2]
        if exec_char in ("x", "s", "t"):
            value += 1
        elif exec_char not in ("-", "S", "T"):
            raise ValueError("执行权限位置只能是 x、s、t、S、T 或 -。")

        if group_index == 0 and exec_char in ("s", "S"):
            special += 4
        elif group_index == 1 and exec_char in ("s", "S"):
            special += 2
        elif group_index == 2 and exec_char in ("t", "T"):
            special += 1
        elif exec_char in ("s", "S", "t", "T"):
            raise ValueError("特殊位位置不正确。")

        mode += value << shifts[group_index]

    return (special << 9) + mode


def mode_to_octal(mode):
    if mode > 0o777:
        return format(mode, "04o")
    return format(mode, "03o")


def mode_to_symbolic(mode):
    pieces = []
    special = (mode >> 9) & 7
    normal = mode & 0o777
    for index, shift in enumerate((6, 3, 0)):
        value = (normal >> shift) & 7
        chars = [
            "r" if value & 4 else "-",
            "w" if value & 2 else "-",
            "x" if value & 1 else "-",
        ]
        if index == 0 and special & 4:
            chars[2] = "s" if value & 1 else "S"
        elif index == 1 and special & 2:
            chars[2] = "s" if value & 1 else "S"
        elif index == 2 and special & 1:
            chars[2] = "t" if value & 1 else "T"
        pieces.append("".join(chars))
    return "".join(pieces)


def permission_description(mode):
    descriptions = []
    normal = mode & 0o777
    for group_index, item in enumerate(PERMISSION_BITS):
        shift = (2 - group_index) * 3
        value = (normal >> shift) & 7
        allowed = []
        for _, label, bit in item[2]:
            if value & bit:
                allowed.append(label)
        if not allowed:
            allowed.append("无权限")
        descriptions.append("%s：%s" % (item[1], "、".join(allowed)))

    special = (mode >> 9) & 7
    special_text = []
    if special & 4:
        special_text.append("setuid")
    if special & 2:
        special_text.append("setgid")
    if special & 1:
        special_text.append("sticky")
    if special_text:
        descriptions.append("特殊位：%s" % "、".join(special_text))
    else:
        descriptions.append("特殊位：无")
    return "\n".join(descriptions)


class ChmodCalculator(tk.Frame):
    def __init__(self, master):
        tk.Frame.__init__(self, master, padx=16, pady=14)
        self.master = master
        self.updating = False
        self.permission_vars = {}
        self.special_vars = {
            "setuid": tk.IntVar(),
            "setgid": tk.IntVar(),
            "sticky": tk.IntVar(),
        }
        self.octal_var = tk.StringVar()
        self.symbolic_var = tk.StringVar()
        self.path_var = tk.StringVar(value="file_or_directory")
        self.command_var = tk.StringVar()
        self.status_var = tk.StringVar(value="就绪")
        self._build_ui()
        self.apply_mode(0o755)

    def _build_ui(self):
        self.master.title("Linux 文件权限计算器")
        self.master.minsize(620, 470)
        self.pack(fill="both", expand=True)

        subtitle = tk.Label(self, text="勾选权限或输入八进制 / rwx 字符串，自动生成 chmod 命令。")
        subtitle.grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 12))

        table = tk.LabelFrame(self, text="权限位", padx=10, pady=8)
        table.grid(row=2, column=0, columnspan=4, sticky="ew")
        for col, text in enumerate(("对象", "读 r", "写 w", "执行 x")):
            tk.Label(table, text=text, font=("Arial", 10, "bold")).grid(row=0, column=col, padx=8, pady=4)

        for row, item in enumerate(PERMISSION_BITS, 1):
            key, label, bits = item
            tk.Label(table, text=label).grid(row=row, column=0, sticky="w", padx=8, pady=4)
            for col, bit_item in enumerate(bits, 1):
                bit_key, bit_label, _ = bit_item
                var = tk.IntVar()
                self.permission_vars[(key, bit_key)] = var
                command = self.update_from_checkboxes
                tk.Checkbutton(table, text=bit_label, variable=var, command=command).grid(
                    row=row, column=col, padx=8, pady=4
                )

        special = tk.LabelFrame(self, text="特殊权限", padx=10, pady=8)
        special.grid(row=3, column=0, columnspan=4, sticky="ew", pady=(10, 0))
        special_items = (
            ("setuid", "setuid：程序以所有者身份运行"),
            ("setgid", "setgid：目录继承用户组 / 程序以组身份运行"),
            ("sticky", "sticky：目录内仅所有者可删除"),
        )
        for col, item in enumerate(special_items):
            key, label = item
            tk.Checkbutton(
                special,
                text=label,
                variable=self.special_vars[key],
                command=self.update_from_checkboxes,
            ).grid(row=0, column=col, sticky="w", padx=(0, 16))

        inputs = tk.LabelFrame(self, text="输入 / 输出", padx=10, pady=8)
        inputs.grid(row=4, column=0, columnspan=4, sticky="ew", pady=(10, 0))
        inputs.columnconfigure(1, weight=1)
        inputs.columnconfigure(3, weight=1)

        tk.Label(inputs, text="八进制").grid(row=0, column=0, sticky="w", padx=(0, 6), pady=4)
        octal_entry = tk.Entry(inputs, textvariable=self.octal_var, width=12)
        octal_entry.grid(row=0, column=1, sticky="ew", pady=4)
        octal_entry.bind("<Return>", self.update_from_octal)
        octal_entry.bind("<FocusOut>", self.update_from_octal)

        tk.Button(inputs, text="应用", command=self.update_from_octal).grid(row=0, column=2, padx=8, pady=4)

        tk.Label(inputs, text="符号").grid(row=1, column=0, sticky="w", padx=(0, 6), pady=4)
        symbolic_entry = tk.Entry(inputs, textvariable=self.symbolic_var)
        symbolic_entry.grid(row=1, column=1, columnspan=2, sticky="ew", pady=4)
        symbolic_entry.bind("<Return>", self.update_from_symbolic)
        symbolic_entry.bind("<FocusOut>", self.update_from_symbolic)

        tk.Button(inputs, text="应用", command=self.update_from_symbolic).grid(row=1, column=3, padx=(8, 0), pady=4)

        tk.Label(inputs, text="路径").grid(row=2, column=0, sticky="w", padx=(0, 6), pady=4)
        path_entry = tk.Entry(inputs, textvariable=self.path_var)
        path_entry.grid(row=2, column=1, columnspan=2, sticky="ew", pady=4)
        path_entry.bind("<KeyRelease>", self.update_command)

        tk.Button(inputs, text="复制命令", command=self.copy_command).grid(row=2, column=3, padx=(8, 0), pady=4)

        preset_frame = tk.LabelFrame(self, text="常用预设", padx=10, pady=8)
        preset_frame.grid(row=5, column=0, columnspan=4, sticky="ew", pady=(10, 0))
        for index, item in enumerate(PRESETS):
            octal, label = item
            text = "%s %s" % (octal, label)
            button = tk.Button(preset_frame, text=text, width=14, command=lambda value=octal: self.apply_octal(value))
            button.grid(row=index // 5, column=index % 5, padx=4, pady=4, sticky="ew")

        result = tk.LabelFrame(self, text="说明", padx=10, pady=8)
        result.grid(row=6, column=0, columnspan=4, sticky="nsew", pady=(10, 0))
        result.columnconfigure(0, weight=1)
        result.rowconfigure(0, weight=1)
        self.rowconfigure(6, weight=1)
        self.description_text = tk.Text(
            result,
            height=5,
            wrap="word",
            borderwidth=0,
            highlightthickness=0,
            state="disabled",
        )
        description_scrollbar = tk.Scrollbar(result, orient="vertical", command=self.description_text.yview)
        self.description_text.configure(yscrollcommand=description_scrollbar.set)
        self.description_text.grid(row=0, column=0, sticky="nsew")
        description_scrollbar.grid(row=0, column=1, sticky="ns")

        command_box = tk.Entry(self, textvariable=self.command_var, state="readonly")
        command_box.grid(row=7, column=0, columnspan=4, sticky="ew", pady=(10, 0))

        status = tk.Label(self, textvariable=self.status_var, anchor="w")
        status.grid(row=8, column=0, columnspan=4, sticky="ew", pady=(8, 0))

        for col in range(4):
            self.columnconfigure(col, weight=1)

    def set_description(self, text):
        self.description_text.configure(state="normal")
        self.description_text.delete("1.0", "end")
        self.description_text.insert("1.0", text)
        self.description_text.configure(state="disabled")

    def current_mode_from_checkboxes(self):
        mode = 0
        for group_index, item in enumerate(PERMISSION_BITS):
            key = item[0]
            shift = (2 - group_index) * 3
            value = 0
            for bit_key, _, bit in item[2]:
                if self.permission_vars[(key, bit_key)].get():
                    value += bit
            mode += value << shift

        special = 0
        if self.special_vars["setuid"].get():
            special += 4
        if self.special_vars["setgid"].get():
            special += 2
        if self.special_vars["sticky"].get():
            special += 1
        return (special << 9) + mode

    def apply_mode(self, mode):
        self.updating = True
        normal = mode & 0o777
        for group_index, item in enumerate(PERMISSION_BITS):
            key = item[0]
            shift = (2 - group_index) * 3
            value = (normal >> shift) & 7
            for bit_key, _, bit in item[2]:
                self.permission_vars[(key, bit_key)].set(1 if value & bit else 0)

        special = (mode >> 9) & 7
        self.special_vars["setuid"].set(1 if special & 4 else 0)
        self.special_vars["setgid"].set(1 if special & 2 else 0)
        self.special_vars["sticky"].set(1 if special & 1 else 0)
        self.octal_var.set(mode_to_octal(mode))
        self.symbolic_var.set(mode_to_symbolic(mode))
        self.set_description(permission_description(mode))
        self.updating = False
        self.update_command()

    def apply_octal(self, value):
        try:
            self.apply_mode(parse_octal_mode(value))
            self.status_var.set("已应用预设 %s" % value)
        except ValueError as error:
            self.show_error(str(error))

    def update_from_checkboxes(self):
        if self.updating:
            return
        mode = self.current_mode_from_checkboxes()
        self.octal_var.set(mode_to_octal(mode))
        self.symbolic_var.set(mode_to_symbolic(mode))
        self.set_description(permission_description(mode))
        self.update_command()
        self.status_var.set("权限已更新")

    def update_from_octal(self, event=None):
        if self.updating:
            return
        try:
            mode = parse_octal_mode(self.octal_var.get())
            self.apply_mode(mode)
            self.status_var.set("已从八进制权限更新")
        except ValueError as error:
            self.show_error(str(error))

    def update_from_symbolic(self, event=None):
        if self.updating:
            return
        try:
            mode = parse_symbolic_mode(self.symbolic_var.get())
            self.apply_mode(mode)
            self.status_var.set("已从符号权限更新")
        except ValueError as error:
            self.show_error(str(error))

    def update_command(self, event=None):
        path = self.path_var.get().strip() or "file_or_directory"
        self.command_var.set("chmod %s %s" % (self.octal_var.get(), path))

    def copy_command(self):
        command = self.command_var.get()
        self.master.clipboard_clear()
        self.master.clipboard_append(command)
        self.status_var.set("已复制：%s" % command)

    def show_error(self, text):
        self.status_var.set(text)
        messagebox.showerror("输入错误", text)


def main():
    root = tk.Tk()
    ChmodCalculator(root)
    root.mainloop()


if __name__ == "__main__":
    main()
