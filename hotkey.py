import json
import os
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk

import keyboard

# 配置文件路径
CONFIG_FILE = "hotkeys.json"


class HotkeyManager:
    def __init__(self, root):
        self.root = root
        self.root.title("热键管理工具")
        self.root.geometry("600x400")
        self.root.resizable(True, True)

        # 存储热键条目：{组合键: {"text": 输出文本, "handler": 回调句柄}}
        self.hotkeys = {}
        self.load_config()

        # 创建 GUI 组件
        self.create_widgets()

        # 启动热键监听（已在注册时添加，无需额外线程）
        # 但需要确保 GUI 不阻塞监听，keyboard 的回调在独立线程运行
        self.running = True
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def create_widgets(self):
        # 顶部输入框架
        frame_top = ttk.Frame(self.root, padding=10)
        frame_top.pack(fill=tk.X)

        ttk.Label(frame_top, text="组合键:").grid(row=0, column=0, sticky=tk.W)
        self.entry_hotkey = ttk.Entry(frame_top, width=20)
        self.entry_hotkey.grid(row=0, column=1, padx=5)
        ttk.Label(frame_top, text="例如: ctrl+alt+a, shift+f1").grid(row=0, column=2, padx=5)

        ttk.Label(frame_top, text="输出文本:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.entry_text = ttk.Entry(frame_top, width=40)
        self.entry_text.grid(row=1, column=1, columnspan=2, padx=5, sticky=tk.W)

        # 按钮框架
        btn_frame = ttk.Frame(frame_top)
        btn_frame.grid(row=2, column=0, columnspan=3, pady=10)
        ttk.Button(btn_frame, text="添加热键", command=self.add_hotkey).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="删除选中", command=self.delete_selected).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="测试输入", command=self.test_input).pack(side=tk.LEFT, padx=5)

        # 热键列表显示
        list_frame = ttk.Frame(self.root, padding=10)
        list_frame.pack(fill=tk.BOTH, expand=True)

        # 列表框 + 滚动条
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.listbox = tk.Listbox(list_frame, yscrollcommand=scrollbar.set, selectmode=tk.SINGLE)
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.listbox.yview)

        # 绑定双击编辑（简单处理：选中后加载到输入框）
        self.listbox.bind('<<ListboxSelect>>', self.on_select)

        # 刷新列表显示
        self.refresh_listbox()

    def load_config(self):
        """从 JSON 文件加载配置并注册热键"""
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for combo, text in data.items():
                        self.register_hotkey(combo, text)
            except Exception as e:
                messagebox.showerror("错误", f"加载配置文件失败: {e}")
        else:
            # 默认添加一些示例热键（可选）
            pass

    def save_config(self):
        """将当前热键保存到 JSON 文件"""
        data = {combo: info["text"] for combo, info in self.hotkeys.items()}
        try:
            with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            messagebox.showerror("错误", f"保存配置文件失败: {e}")

    def register_hotkey(self, combo, text):
        """注册热键，返回是否成功"""
        try:
            # 定义回调，注意要使用闭包捕获 text
            def callback(t=text):
                # 稍微延迟确保按键弹起
                time.sleep(0.05)
                keyboard.write(t)

            handler = keyboard.add_hotkey(combo, callback)
            self.hotkeys[combo] = {"text": text, "handler": handler}
            return True
        except Exception as e:
            messagebox.showerror("错误", f"无法注册热键 {combo}: {e}")
            return False

    def unregister_hotkey(self, combo):
        """注销单个热键"""
        if combo in self.hotkeys:
            try:
                keyboard.remove_hotkey(self.hotkeys[combo]["handler"])
            except Exception as e:
                print(f"移除热键 {combo} 失败: {e}")
            finally:
                del self.hotkeys[combo]

    def refresh_listbox(self):
        """更新列表框显示"""
        self.listbox.delete(0, tk.END)
        for combo, info in self.hotkeys.items():
            display = f"{combo} -> {info['text'][:30]}{'...' if len(info['text']) > 30 else ''}"
            self.listbox.insert(tk.END, display)

    def add_hotkey(self):
        """添加新热键"""
        combo = self.entry_hotkey.get().strip()
        text = self.entry_text.get().strip()
        if not combo or not text:
            messagebox.showwarning("警告", "组合键和输出文本不能为空")
            return

        # 检查是否已存在
        if combo in self.hotkeys:
            # 如果存在，询问是否覆盖
            if not messagebox.askyesno("确认", f"热键 {combo} 已存在，是否覆盖？"):
                return
            else:
                self.unregister_hotkey(combo)

        # 尝试注册
        if self.register_hotkey(combo, text):
            self.save_config()
            self.refresh_listbox()
            self.entry_hotkey.delete(0, tk.END)
            self.entry_text.delete(0, tk.END)

    def delete_selected(self):
        """删除选中的热键"""
        selection = self.listbox.curselection()
        if not selection:
            messagebox.showinfo("提示", "请先选择要删除的热键")
            return

        # 获取选中行对应的组合键
        idx = selection[0]
        display_text = self.listbox.get(idx)
        combo = display_text.split(" -> ")[0]  # 简单提取，可能存在歧义但假设唯一
        # 更可靠的方式是保存 combo 列表映射
        # 这里用组合键查找
        found_combo = None
        for c in self.hotkeys.keys():
            if display_text.startswith(c + " ->"):
                found_combo = c
                break

        if found_combo and messagebox.askyesno("确认", f"确定删除热键 {found_combo} 吗？"):
            self.unregister_hotkey(found_combo)
            self.save_config()
            self.refresh_listbox()

    def test_input(self):
        """测试当前输入框中的文本（直接模拟输入）"""
        text = self.entry_text.get().strip()
        if text:
            keyboard.write(text)

    def on_select(self, event):
        """选中列表框项时，将热键和文本加载到输入框（方便编辑）"""
        selection = self.listbox.curselection()
        if not selection:
            return
        idx = selection[0]
        display_text = self.listbox.get(idx)
        # 提取 combo
        for combo, info in self.hotkeys.items():
            if display_text.startswith(combo + " ->"):
                self.entry_hotkey.delete(0, tk.END)
                self.entry_hotkey.insert(0, combo)
                self.entry_text.delete(0, tk.END)
                self.entry_text.insert(0, info["text"])
                break

    def on_closing(self):
        """窗口关闭时清理热键"""
        self.running = False
        # 注销所有热键
        for combo in list(self.hotkeys.keys()):
            self.unregister_hotkey(combo)
        self.root.destroy()


def main():
    # 检查是否以管理员权限运行（Windows）
    import sys
    if sys.platform == 'win32':
        import ctypes
        if not ctypes.windll.shell32.IsUserAnAdmin():
            messagebox.showwarning("权限不足", "建议以管理员身份运行，否则热键可能无效。")

    root = tk.Tk()
    app = HotkeyManager(root)
    root.mainloop()


if __name__ == "__main__":
    main()