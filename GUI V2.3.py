import time  # 确保导入time模块
import tkinter as tk
from tkinter import Frame
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.font_manager import FontProperties
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from matplotlib.figure import Figure
import requests
from io import BytesIO
from PIL import Image, ImageTk, Image
import webbrowser
import serial
import serial.tools.list_ports
from tkinter import messagebox
import threading
import re
import sys
import csv
import random
import secrets







# 创建主窗口
root = tk.Tk()
root.title("“基于智能超表面时间捷变的轻量化测向系统")

# 设置窗口的大小
root.geometry("1260x800")

#
#
# 串口连接模块
#
#
# 创建一个Frame来组合组件
ser_Frame= tk.Frame(root, borderwidth=2, relief="sunken")
ser_Frame.place(x=1050, y=10, width=200, height=160)
label_font = ("SimHei", 16)  # 定义字体和大小
Lora_COM = tk.Label(ser_Frame, width=32, height=1, text="串口号选择", relief='groove', bd=5, font=label_font)
Lora_COM.place(x=10, y=10, width=180, height=40)

# 创建一个用于存储选中值的变量
selected_Lora_COM = tk.StringVar()
# 定义获取串口列表的函数
def refresh_com_ports():
    global menu_Lora_COM  # 引用全局变量
    # 清空当前的菜单项
    menu_Lora_COM.delete(0, 'end')
    # 获取系统中的串口列表
    ports = serial.tools.list_ports.comports()
    # 添加串口号到下拉菜单
    for port, desc, hwid in sorted(ports):
        menu_Lora_COM.add_command(label=port, command=lambda value_COM=port: selected_Lora_COM.set(value_COM))

# 定义下拉框的选项列表
Lora_COMs = []
# 创建一个 OptionMenu 控件
menu_Lora_COM = tk.Menu(ser_Frame)
for Lora_COM in Lora_COMs:
    menu_Lora_COM.add_command(label=Lora_COM, command=lambda value_Lora_COM=Lora_COM: selected_Lora_COM.set(value_Lora_COM))
# 创建一个 Entry 控件作为下拉框的显示部分
entry_Lora_COM = tk.Entry(ser_Frame, textvariable=selected_Lora_COM, width=32, relief='sunken', bd=5, justify="center", font=label_font)
entry_Lora_COM.place(x=10, y=60, width=180, height=40)

# 将 Menu 绑定到 Entry 控件，实现下拉选择功能
def show_menu_Lora_COM(event):
    refresh_com_ports()  # 刷新串口列表
    menu_Lora_COM.post(event.x_root, event.y_root)
entry_Lora_COM.bind('<Button-1>', show_menu_Lora_COM)
# 定义一个回调函数，当选项改变时调用

def on_Lora_COM_changed(*args):
    # 使用第一个参数，即变量名称，获取当前值
    value_Lora_COM = selected_Lora_COM.get()
    print(f"选中的选项是: {value_Lora_COM}")
selected_Lora_COM.trace("w", on_Lora_COM_changed) # 为变量添加追踪器，当选项改变时调用回调函数

# 定义一个串口对象和连接状态标志
ser = None
is_connected = False
buffer = ""
def on_close():
    global ser, is_connected  # 引用全局变量
    if is_connected:  # 如果串口已连接，则关闭它
        ser.close()  # 关闭串口
        is_connected = False  # 更新连接状态
        # 更新指示灯状态
        update_connection_indicator(is_connected)
    messagebox.showinfo("提示", "程序退出，串口已关闭。")
    root.destroy()  # 销毁主窗口并退出程序
    
# 绑定窗口关闭事件
#root.protocol("WM_DELETE_WINDOW", on_close)
root.protocol("WM_DELETE_WINDOW", lambda: (canvas_phi.get_tk_widget().destroy() if canvas_phi else None,
                                            canvas_theta.get_tk_widget().destroy() if canvas_theta else None,
                                            on_close,
                                            root.destroy()))

# 定义连接串口的函数
def on_button_connect():
    global ser, is_connected
    if not is_connected:
        try:
            # 获取当前选中的串口名称
            selected_COM = selected_Lora_COM.get()
            # 尝试建立串口连接
            ser = serial.Serial(selected_COM, 9600, timeout=1)
            is_connected = True
            # 更新指示灯状态
            update_connection_indicator(is_connected)
            messagebox.showinfo("成功", f"成功连接到串口: {selected_COM}")
            # 请在合适的地方启动串口接收数据的线程
            receive_thread = threading.Thread(target=receive_data)
            receive_thread.daemon = True  # 设置为守护线程，以便在主程序退出时自动结束
            receive_thread.start()
        except serial.SerialException as e:
            messagebox.showerror("错误", f"无法连接到串口: {selected_COM}\n错误信息: {e}")
        except Exception as e:
            messagebox.showerror("错误", f"发生未知错误: {e}")
    else:
        messagebox.showerror("错误", "串口已经连接")
label_font = ("SimHei", 18)  # 定义字体和大小
Lora_connect = tk.Button(ser_Frame, command=on_button_connect, width=22, height=1, text="连 接", relief='raised', bd=8, font=label_font)
Lora_connect.place(x=10, y=110, width=150, height=40)

# 创建连接状态指示灯
def update_connection_indicator(is_connected):
    color = "green" if is_connected else "red"
    connection_indicator.config(bg=color)
# 使用标准的 tkinter Label 控件
connection_indicator = tk.Label(ser_Frame, text=" ", width=10, height=3, relief='flat', font=("SimHei", 16))
connection_indicator.place(x=170, y=120,width=20, height=20)  # 根据你的布局调整位置
update_connection_indicator(0)

#
#
#
#
#
#
# 串口收发模块
#
#
# 定义发送数据到串口的函数
def send_data(data):
    global ser, is_connected  # 引用全局变量
    if is_connected:  # 如果串口已连接
        try:
            ser.write(data.encode())  # 发送数据，需要先转为字节串
            messagebox.showinfo("成功", "数据发送成功！")
        except serial.SerialException as e:
            messagebox.showerror("错误", f"发送数据失败: {e}")
        except Exception as e:
            messagebox.showerror("错误", f"发生未知错误: {e}")
    else:
        messagebox.showwarning("警告", "请先建立串口连接！")
# 串口接收函数
def receive_data():
    global ser, buffer, is_connected
    while is_connected:
        try:
            # 检查串口是否有数据待读取
            if ser.in_waiting > 0:
                # 读取所有可用的数据
                data = ser.read(ser.in_waiting).decode('ascii')
                print(data)
                # 将接收到的数据追加到缓冲区
                buffer += data

                # 检查缓冲区中的数据是否包含完整的帧
                while 'st' in buffer:
                    # 查找 "st" 的位置
                    start_index = buffer.index('st')
                    # 尝试找到 "en" 的位置
                    en_index = buffer.find('en', start_index)
                    if en_index != -1 and en_index + 3 <= len(buffer):  # "en" 后面应该还有至少一个字节
                        # 提取完整的数据帧
                        frame_end = en_index + 3  # "en" 后面是结束的字节
                        frame = buffer[start_index:frame_end]
                        # 处理完整的数据帧
                        process_frame(frame)  # 处理数据帧
                        # 移除已处理的数据帧
                        buffer = buffer[frame_end:]
                    else:
                        # 如果没有找到完整的 "en"+字节，等待更多数据
                        break
            import time
            # 避免CPU占用过高
            time.sleep(0.01)
        except Exception as e:
            messagebox.showerror("错误", "接收数据失败: " + str(e))
            is_connected = False
            break

#
#
# 系统控制
#
#
#
# 创建一个Frame来组合组件
set_Frame= tk.Frame(root, borderwidth=2, relief="sunken")
set_Frame.place(x=740, y=10, width=300, height=160)
# 创建参数配置模块
label_font = ("SimHei", 20,"bold")  # 定义字体和大小
Para_title = tk.Label(set_Frame, text="目标选择", relief='groove', bd=10, font=label_font)
Para_title['width'] = 42  # 设置标签宽度为36字符
Para_title['height'] = 2    # 设置标签高度为2行

Para_title.place(x=10, y=10, width=280, height=50)

label_font = ("SimHei", 12)  # 定义字体和大小
Para_Channel = tk.Label(set_Frame, width=32, height=1, text="信道选择", relief='groove', bd=5, font=label_font)

Para_Channel.place(x=10, y=70, width=80, height=40)
# 创建一个用于存储选中值的变量
selected_channel = tk.StringVar()
# 定义下拉框的选项列表
channels = ['信道1:2412MHz', '信道2:2417MHz', '信道3:2422MHz','信道4:2427MHz','信道5:2432MHz','信道6:2437MHz','信道7:2442MHz',\
            '信道8:2447MHz','信道9:2452MHz','信道10:2457MHz','信道11:2462MHz','信道12:2467MHz','信道13:2472MHz','信道14:2484MHz',\
            '信道36:5180MHz','信道38:5190MHz','信道40:5200MHz','信道42:5210MHz','信道44:5220MHz','信道46:5230MHz','信道48:5340MHz','信道50:5250MHz',\
            '信道149:5745MHz','信道151:5755MHz','信道153:5765MHz','信道155:5775MHz','信道157:5785MHz','信道159:5795MHz','信道161:5805MHz','信道165:5825MHz']

# 创建一个 OptionMenu 控件
menu_channel = tk.Menu(set_Frame)
for channel in channels:
    menu_channel.add_command(label=channel, command=lambda value_channel=channel: selected_channel.set(value_channel))
# 创建一个 Entry 控件作为下拉框的显示部分
entry_channel = tk.Entry(set_Frame, textvariable=selected_channel, width=32, relief='sunken', bd=5, justify="center", font=label_font)

entry_channel.place(x=90, y=70, width=200, height=40)
# 将 Menu 绑定到 Entry 控件，实现下拉选择功能
def show_menu_channel(event):
    menu_channel.post(event.x_root, event.y_root)
entry_channel.bind('<Button-1>', show_menu_channel)
# 定义一个回调函数，当选项改变时调用
# 定义一个回调函数，当信道选项改变时调用
def on_channel_changed(*args):
    value_channel = selected_channel.get()
    data_to_send = f"stCH{value_channel[2:]}en"
    # 调用 send_data 函数发送数据
    send_data(data_to_send)
    # 使用第一个参数，即变量名称，获取当前值
    print(f"{data_to_send}")
    print(f"选中的选项是: {value_channel}")



# 为信道选择的下拉框添加事件追踪器
selected_channel.trace("w", on_channel_changed)

label_font = ("SimHei", 12)  # 定义字体和大小
Para_MAC = tk.Label(set_Frame, width=32, height=1, text="MAC选择", relief='groove', bd=5, font=label_font)
Para_MAC.place(x=10, y=110, width=80, height=40)
# 创建一个用于存储选中值的变量
selected_mac = tk.StringVar()
# 定义下拉框的选项列表

macs = []
# 创建一个 OptionMenu 控件
menm_mac = tk.Menu(set_Frame)
for mac in macs:
    menm_mac.add_command(label=mac.upper(), command=lambda value_mac=mac: selected_mac.set(value_mac))
# 创建一个 Entry 控件作为下拉框的显示部分
entry_mac = tk.Entry(set_Frame, textvariable=selected_mac, width=32, relief='sunken', bd=5, justify="center", font=label_font)
entry_mac.place(x=90, y=110,width=200, height=40)


# 定义一个类来重定向print的输出到Tkinter的Text组件
class TextRedirector:
    def __init__(self, text_widget):
        self.text_widget = text_widget

    def write(self, str):
        self.text_widget.insert(tk.END, str)

    def flush(self):
        pass  # 这个方法在Python 3中不是必需的
    
# 创建一个Frame来组合组件
TEXT_Frame= tk.Frame(root, borderwidth=2, relief="sunken")
TEXT_Frame.place(x=740, y=180, width=510, height=220)
# 创建一个文本框用于显示打印内容
text_widget = tk.Text(TEXT_Frame, height=15, width=50)
text_widget.place(x=10, y=10, width=490, height=200)
"""
# 创建TextRedirector实例
redirector = TextRedirector(text_widget)
# 重定向sys.stdout到TextRedirector
sys.stdout = redirector
# 测试print函数
# print("Hello, this is a test print!")
"""




# 创建一个Frame来组合组件
DMA_Frame= tk.Frame(root, borderwidth=2, relief="sunken")
DMA_Frame.place(x=740, y=630, width=350, height=140)

label_font = ("SimHei", 14)  # 定义字体和大小
Para_Power = tk.Label(DMA_Frame, width=16, height=1, text="DMA接收功率", relief='groove', bd=5, font=label_font)
Para_Power.place(x=10, y=10, width=120, height=40)
# 创建 Entry 控件并设置其值
# 创建一个 StringVar 对象
text_Power = tk.StringVar()
label_font = ("SimHei", 16,"bold")  # 定义字体和大小
entry_Power = tk.Entry(DMA_Frame, textvariable=text_Power, width=16, relief='sunken', bd=5, font=label_font, justify="center")
entry_Power.place(x=10, y=60, width=120, height=70)
def update_rssi_power(new_rssi_value):

    try:
        # 直接更新 StringVar 对象的值，不进行范围检查
        text_Power.set(f"{new_rssi_value} dBm")
    except Exception as e:
        # 如果有错误，显示错误消息
        messagebox.showerror("错误", f"更新 RSSI 时发生错误: {e}")
        
# label_font = ("SimHei", 14)  # 定义字体和大小
# Para_DMA_Code = tk.Label(DMA_Frame, width=32, height=1, text="DMA码字", relief='groove', bd=5, font=label_font)
# Para_DMA_Code.place(x=300, y=20, width=80, height=40)

# 假设我们有一个数组
DMA_Code = [["0", "0", "0", "0", "0", "0", "0", "0"],
            ["0", "0", "0", "0", "0", "0", "0", "0"],
            ["0", "0", "0", "0", "0", "0", "0", "0"],
            ["0", "0", "0", "0", "0", "0", "0", "0"]]

DMA_code_Frame= tk.Frame(DMA_Frame, borderwidth=2, relief="raised")
DMA_code_Frame.place(x=140, y=20, width=192, height=100)
# 使用嵌套的循环遍历数组并创建 Entry 控件
entries = []
for i, row in enumerate(DMA_Code):
    for j, item in enumerate(row):
        # 创建 Entry 控件并设置其值
        entry_DMA_Code = tk.Label(DMA_code_Frame,  text=" ", width=10, height=3, relief='raised', font=("SimHei", 16))
        entry_DMA_Code.place(x=4+j*23, y=4+i*23, width=20, height=20)
        entry_DMA_Code.config(bg="yellow")
        entries.append(entry_DMA_Code)

def update_dma_code(new_dma_code_list):
    """
    更新 DMA 码字显示的函数。
    
    :param new_dma_code_list: 新的 DMA 码字列表，应为二维列表
    """
    global DMA_Code  # 引用全局变量
    DMA_Code = new_dma_code_list  # 更新全局 DMA_Code 数组
    # 通过嵌套循环遍历数组并更新每个 Entry 控件
    # 使用嵌套的循环遍历数组并创建 Entry 控件
    for i, row in enumerate(DMA_Code):
            # 创建 Entry 控件并设置其值
        for j, item in enumerate(row):
            entry_DMA_Code=entries[i * 8 + j]
            color = 'red' if DMA_Code[i][j] =='1' else 'yellow'
            entry_DMA_Code.config(bg=color)

# 创建一个Frame来组合组件
lora_Frame1= tk.Frame(root, borderwidth=2, relief="sunken")
lora_Frame1.place(x=740, y=410, width=510, height=110)
# 创建Lora信息显示模块
label_font = ("SimHei", 18,"bold")  # 定义字体和大小
Lora_title = tk.Label(lora_Frame1, text="空中平台物理层密钥", relief='groove', bd=10, font=label_font)
Lora_title['width'] = 42  # 设置标签宽度为36字符
Lora_title['height'] = 2    # 设置标签高度为2行
Lora_title.place(x=10, y=10, width=250, height=50)

label_font = ("SimHei", 16)  # 定义字体和大小
Lora_Power = tk.Label(lora_Frame1, width=32, height=1, text="接收信号强度", relief='groove', bd=5, font=label_font)
Lora_Power.place(x=270, y=15, width=150, height=40)
# 创建 Entry 控件并设置其值
# 创建一个 StringVar 对象
text_Lora_Power = tk.StringVar()


label_font = ("SimHei", 16)  # 定义字体和大小
entry_Lora_Power = tk.Entry(lora_Frame1, textvariable=text_Lora_Power, width=32, relief='sunken', bd=5, font=label_font, justify="center")
entry_Lora_Power.place(x=420, y=15, width=80, height=40)

label_font = ("SimHei", 16)  # 定义字体和大小
Lora_Key = tk.Label(lora_Frame1, width=32, height=1, text="密钥序列", relief='groove', bd=5, font=label_font)
Lora_Key.place(x=10, y=60, width=100, height=40)
# 创建 Entry 控件并设置其值
# 创建一个 StringVar 对象
text_Lora_Key = tk.StringVar()


label_font = ("SimHei", 16)  # 定义字体和大小
entry_Lora_Key = tk.Entry(lora_Frame1, textvariable=text_Lora_Key, width=32, relief='sunken', bd=5, font=label_font, justify="center")
entry_Lora_Key.place(x=110, y=60, width=390, height=40)

def update_lora_key_sequence(new_key_sequence):
    """
    更新 Lora 密钥序列的显示。

    :param new_key_sequence: 新的 Lora 密钥序列
    """
    # 更新 StringVar 对象的值
    text_Lora_Key.set(new_key_sequence)
    print(f"Lora密钥序列已更新为: {new_key_sequence}")
def generate_key(char_value,key_length=30):
    # 设置随机数生成器的种子
    random.seed(char_value)
    key_sequence = ''.join(random.choice('01') for _ in range(key_length))
    return key_sequence
    # 设置密码学安全的随机数生成器的种子
    #secrets.SystemRandom().seed(char_value)
    #key_sequence = [secrets.choice('01') for _ in range(key_length)]
    #return ''.join(key_sequence)
    
    
# 创建一个Frame来组合组件
lora_Frame2= tk.Frame(root, borderwidth=2, relief="sunken")
lora_Frame2.place(x=740, y=520, width=510, height=110)
# 创建Lora信息显示模块
label_font = ("SimHei", 18,"bold")  # 定义字体和大小
Lora_title2 = tk.Label(lora_Frame2, text="控制中心物理层密钥", relief='groove', bd=10, font=label_font)
Lora_title2['width'] = 42  # 设置标签宽度为36字符
Lora_title2['height'] = 2    # 设置标签高度为2行
Lora_title2.place(x=10, y=10, width=250, height=50)

label_font = ("SimHei", 16)  # 定义字体和大小
Lora_Power2 = tk.Label(lora_Frame2, width=32, height=1, text="接收信号强度", relief='groove', bd=5, font=label_font)
Lora_Power2.place(x=270, y=15, width=150, height=40)
# 创建 Entry 控件并设置其值
# 创建一个 StringVar 对象
text_Lora_Power2 = tk.StringVar()


label_font = ("SimHei", 16)  # 定义字体和大小
entry_Lora_Power2 = tk.Entry(lora_Frame2, textvariable=text_Lora_Power, width=32, relief='sunken', bd=5, font=label_font, justify="center")
entry_Lora_Power2.place(x=420, y=15, width=80, height=40)

label_font = ("SimHei", 16)  # 定义字体和大小
Lora_Key2 = tk.Label(lora_Frame2, width=32, height=1, text="密钥序列", relief='groove', bd=5, font=label_font)
Lora_Key2.place(x=10, y=60, width=100, height=40)
# 创建 Entry 控件并设置其值
# 创建一个 StringVar 对象
text_Lora_Key2= tk.StringVar()


label_font = ("SimHei", 16)  # 定义字体和大小
entry_Lora_Key2 = tk.Entry(lora_Frame2, textvariable=text_Lora_Key, width=32, relief='sunken', bd=5, font=label_font, justify="center")
entry_Lora_Key2.place(x=110, y=60, width=390, height=40)

def update_lora_key_sequence2(new_key_sequence):
    """
    更新 Lora 密钥序列的显示。

    :param new_key_sequence: 新的 Lora 密钥序列
    """
    # 更新 StringVar 对象的值
    text_Lora_Key2.set(new_key_sequence)
    print(f"Lora密钥序列已更新为: {new_key_sequence}")






def update_angle_charts1(phi_value, theta_value):
    global canvas_phi, canvas_theta
    
    # 更新方位角度谱
    phi_zeros = np.zeros(181, dtype=int)
    phi_zeros[phi_value] = 1
    
    if canvas_phi is None:
        fig_phi = Figure(figsize=(3.75, 2.4))
        ax_phi = fig_phi.add_subplot(111)
        with FigureCanvasTkAgg(fig_phi, master=phi_frame) as canvas_phi:
            canvas_phi.draw()
            ax_phi.plot(phi, phi_zeros)
            canvas_phi.get_tk_widget().grid(row=4, column=16, rowspan=7, columnspan=6, sticky='nsew')
    else:
        canvas_phi.figure.clf()
        ax_phi = canvas_phi.figure.add_subplot(111)
        ax_phi.plot(phi, phi_zeros)
        canvas_phi.draw()

    # 更新俯仰角度谱
    theta_zeros = np.zeros(91, dtype=int)
    theta_zeros[theta_value] = 1
    
    if canvas_theta is None:
        fig_theta = Figure(figsize=(3.85, 2.4))
        ax_theta = fig_theta.add_subplot(111)
        with FigureCanvasTkAgg(fig_theta, master=theta_frame) as canvas_theta:
            canvas_theta.draw()
            ax_theta.plot(theta, theta_zeros)
            canvas_theta.get_tk_widget().grid(row=4, column=22, rowspan=7, columnspan=10, sticky='nsew')
    else:
        canvas_theta.figure.clf()
        ax_theta = canvas_theta.figure.add_subplot(111)
        ax_theta.plot(theta, theta_zeros)
        canvas_theta.draw()


def refresh_mac_list(new_macs):
    global menm_mac  # 引用全局变量
    global selected_mac  # 引用全局变量

    # 清空当前的菜单项
    menm_mac.delete(0, 'end')
    
    # 为每个MAC地址添加一个选项到下拉菜单中
    for mac in new_macs:
        menm_mac.add_command(label=mac.upper(), command=lambda value_mac=mac: selected_mac.set(value_mac))
    
    # 如果新列表不为空，则设置默认选中项
    # if new_macs:
    #    selected_mac.set(new_macs[0])

    # 重新绑定下拉菜单到 Entry 控件
    show_menm_mac(None)  # 传递 None 以避免调用 post() 方法
# 将 Menu 绑定到 Entry 控件，实现下拉选择功能
def show_menm_mac(event=None):
    if event is not None:
        menm_mac.post(event.x_root, event.y_root)
    else:
        # 可以在这里添加代码，用于在没有 event 时显示菜单
        # 例如，使用固定的屏幕坐标或使用 entry_mac 的坐标
        x = 0  # 此处的 x 需要根据您的界面布局进行调整
        y = 0  # 此处的 y 需要根据您的界面布局进行调整
        #menm_mac.post(x, y)

entry_mac.bind('<Button-1>', show_menm_mac)
# 定义一个回调函数，当选项改变时调用
def on_mac_changed(*args):
    # 使用第一个参数，即变量名称，获取当前值
    txt_val = "TP-Link Corporation Limited"
    value_mac = selected_mac.get()
    print(f"选中的选项是: {value_mac}")
    data_to_send = f"stM{value_mac}en"
    # 调用 send_data 函数发送数据
    send_data(data_to_send)
    text_mac.set(value_mac.upper())
    text_type.set(txt_val)
    manufacturer=search_in_csv(value_mac)
    print(manufacturer)
    update_manufacturer_display(manufacturer)
selected_mac.trace("w", on_mac_changed) # 为变量添加追踪器，当选项改变时调用回调函数


# 确保已经有了这些变量的初始化
phi_zeros = np.zeros(181, dtype=int)
theta_zeros = np.zeros(91, dtype=int)
phi = np.linspace(0, 180, 181)
theta = np.linspace(0, 90, 91)



# 确保 process_frame 函数已定义，用于处理数据帧
def process_frame(frame):
    print(f"接收到数据帧: {frame}")
    # 解析MAC地址数据
    mac_pattern = r'stM(.*?)en[ -~]'
    # 使用正则表达式搜索文本
    mac_match = re.search(mac_pattern, frame)
    if mac_match:
        # 去除帧头和帧尾后的部分
        frame_content = mac_match.group(1).strip()
        frame_content=frame_content.upper()
        # 按空格分割MAC地址，去除可能的前后空白字符
        mac_list = frame_content.split()
    else:
        # 如果没有找到匹配的字符串，返回空列表
        mac_list= []
    if mac_list:
        # MAC 地址提取并验证成功，更新下拉列表
        refresh_mac_list(mac_list)
        # 假设 mac_list 不为空，设置第一个MAC地址为默认选中项
        # if mac_list[0] != selected_mac.get():
        #    selected_mac.set(mac_list[0])  # 触发 on_mac_changed 回调函数

    # 解析角度数据
    angle_pattern  = r'stA(.*?)en[ -~]'
    angle_match = re.search(angle_pattern, frame)
    if angle_match:
        # 去除帧头和帧尾后的部分
        frame_content = angle_match.group(1).strip()
        angle_list = frame_content.split()
        print(angle_list)
    else:
        # 如果没有找到匹配的字符串，返回空列表
        angle_list= []
    if angle_list:
        try:
            phi_value = float(angle_list[0])
            theta_value = float(angle_list[1])
            text_phi.set(str(phi_value))  # 更新方位角 Entry 控件
            text_theta.set(str(theta_value))  # 更新俯仰角 Entry 控件
            # 更新角度谱图表
            # update_angle_charts(phi_value,theta_value)
            # 使用 root.after() 调用 update_gui() 函数来更新 GUI
            # root.after(0, update_angle_charts(round(phi_value),round( theta_value)), frame)
        except ValueError:
            pass  # 忽略异常，程序继续执行

    # 解析GPS数据
    gps_pattern  = r'stGPS(.*?)en[ -~]'
    gps_match = re.search(gps_pattern, frame)
    if gps_match:
        # 去除帧头和帧尾后的部分
        frame_content = gps_match.group(1).strip()
        gps_list = frame_content.split()
        print(gps_list)
    else:
        # 如果没有找到匹配的字符串，返回空列表
        gps_list= []
    if gps_list:
        try:
            longitude_value = float(gps_list[0])
            latitude_value = float(gps_list[1])
            altitude_value = float(gps_list[2])
            text_longitude.set(str(longitude_value))  # 更新方位角 Entry 控件
            text_latitude.set(str(latitude_value))  # 更新俯仰角 Entry 控件
            text_altitude.set(str(altitude_value))
        except ValueError:
            pass  # 忽略异常，程序继续执行    

    # 解析DMA码字数据
    dma_pattern  = r'stD(.*?)en[ -~]'
    dma_match = re.search(dma_pattern, frame)
    if dma_match:
        # 去除帧头和帧尾后的部分
        frame_content = dma_match.group(1).strip()
        # 按空格分割，去除可能的前后空白字符
        dma_list = frame_content.split()
    else:
        # 如果没有找到匹配的字符串，返回空列表
        dma_list= []
    if dma_list:
        try:
            dma_code = int(dma_list[0])
            dma_data=read_specific_row(dma_code)
            if(len(dma_data)==8):
                new_dma_code=[dma_data,dma_data,dma_data,dma_data]
            if(len(dma_data)==32):
                new_dma_code=[dma_data[i * 8:(i + 1) * 8] for i in range(4)]
                # 示例：更新 DMA 码字
            print(new_dma_code)
            update_dma_code(new_dma_code)
            new_rssi_value = int(dma_list[1])
            update_rssi_power(new_rssi_value)
        except ValueError: 
            pass  # 忽略异常，程序继续执行
    # 使用 root.after() 调用 update_gui() 函数来更新 GUI
    root.after(0, update_gui, frame)


def read_specific_row(row_number,csv_filename='dma.csv'):
    """
    读取CSV文件中指定行的数据。

    :param csv_filename: CSV文件的路径
    :param row_number: 要读取的行号（从0开始计数）
    """
    try:
        with open(csv_filename, mode='r', encoding='utf-8') as csvfile:
            reader = csv.reader(csvfile)
            # 遍历CSV文件中的每一行
            for index, row in enumerate(reader):
                if index == row_number:
                    return row
    except FileNotFoundError:
        messagebox.showerror("错误",f"文件 {csv_filename} 未找到。")
        return None
    except Exception as e:
        messagebox.showerror("错误", f"读取文件时发生错误: {e}")
        return None

def update_gui(frame):
    # 这里添加更新 GUI 的代码
    # 例如，显示接收到的数据帧：
    lora_rss=ord(frame[-1])
    print(lora_rss)
    key_sequence=generate_key(lora_rss)
    print(f"生成的密钥序列: {key_sequence}")
    text_Lora_Power.set(str(lora_rss-137)+"dBm")
    random_number = random.choice([0, 1])
    text_Lora_Power2.set(str(lora_rss+random_number-137)+"dBm")
    update_lora_key_sequence(key_sequence)
    update_lora_key_sequence2(key_sequence)
    #messagebox.showinfo("接收到的数据帧", frame)


GPS_Frame = tk.Frame(root, borderwidth=2, relief="sunken")
GPS_Frame.place(x=10, y=410, width=210, height=200) 
# 创建GPS信息显示模块
label_font = ("SimHei", 20,"bold")  # 定义字体和大小
GPS_title = tk.Label(GPS_Frame, text="无人机坐标", relief='groove', bd=10, font=label_font)
GPS_title['width'] = 42  # 设置标签宽度为36字符
GPS_title['height'] = 2    # 设置标签高度为2行

GPS_title.place(x=10, y=10, width=190, height=60) 
label_font = ("SimHei", 16)  # 定义字体和大小
GPS_longitude = tk.Label(GPS_Frame, width=32, height=1, text="经度", relief='groove', bd=5, font=label_font)
GPS_longitude.grid(row=18, column=0, columnspan=8)
GPS_longitude.place(x=10, y=70, width=60, height=40)
# 创建 Entry 控件并设置其值
# 创建一个 StringVar 对象
text_longitude = tk.StringVar()
# 设置 StringVar 对象的值
# text_longitude.set("113.64888")
label_font = ("SimHei", 16)  # 定义字体和大小
entry_longitude = tk.Entry(GPS_Frame, textvariable=text_longitude, width=32, relief='sunken', bd=5, font=label_font, justify="center")
entry_longitude.grid(row=19, column=0, columnspan=8)
entry_longitude.place(x=70, y=70, width=130, height=40)

label_font = ("SimHei", 16)  # 定义字体和大小
GPS_latitude = tk.Label(GPS_Frame, width=32, height=1, text="纬度", relief='groove', bd=5, font=label_font)
GPS_latitude.place(x=10, y=110, width=60, height=40) 
# 创建 Entry 控件并设置其值
# 创建一个 StringVar 对象
text_latitude = tk.StringVar()
# 设置 StringVar 对象的值
# text_latitude.set("34.79055")
label_font = ("SimHei", 16)  # 定义字体和大小
entry_latitude = tk.Entry(GPS_Frame, textvariable=text_latitude, width=32, relief='sunken', bd=5, font=label_font, justify="center")
entry_latitude.place(x=70, y=110, width=130, height=40) 
label_font = ("SimHei", 16)  # 定义字体和大小
GPS_altitude = tk.Label(GPS_Frame, width=32, height=1, text="高度", relief='groove', bd=5, font=label_font)
#GPS_time.grid(row=22, column=0, columnspan=8)
GPS_altitude.place(x=10, y=150, width=60, height=40)
# 创建 Entry 控件并设置其值
# 创建一个 StringVar 对象
text_altitude = tk.StringVar()
# 设置 StringVar 对象的值
# text_altitude.set("98.55m")
label_font = ("SimHei", 16)  # 定义字体和大小
entry_altitude = tk.Entry(GPS_Frame, textvariable=text_altitude, width=32, relief='sunken', bd=5, font=label_font, justify="center")
entry_altitude.place(x=70, y=150, width=130, height=40)



GPS_target_Frame = tk.Frame(root, borderwidth=2, relief="sunken")
GPS_target_Frame.place(x=10, y=610, width=210, height=160) 
# 创建目标GPS信息显示模块
label_font = ("SimHei", 20,"bold")  # 定义字体和大小
GPS_target_title = tk.Label(GPS_target_Frame, text="目标坐标", relief='groove', bd=10, font=label_font)
GPS_target_title['width'] = 42  # 设置标签宽度为36字符
GPS_target_title['height'] = 2    # 设置标签高度为2行

GPS_target_title.place(x=10, y=10, width=190, height=60) 
label_font = ("SimHei", 16)  # 定义字体和大小
GPS_target_longitude = tk.Label(GPS_target_Frame, width=32, height=1, text="经度", relief='groove', bd=5, font=label_font)
GPS_target_longitude.grid(row=18, column=0, columnspan=8)
GPS_target_longitude.place(x=10, y=70, width=60, height=40)
# 创建 Entry 控件并设置其值
# 创建一个 StringVar 对象
text_target_longitude = tk.StringVar()
# 设置 StringVar 对象的值
# text_longitude.set("113.64888")
label_font = ("SimHei", 16)  # 定义字体和大小
entry_target_longitude = tk.Entry(GPS_target_Frame, textvariable=text_target_longitude, width=32, relief='sunken', bd=5, font=label_font, justify="center")
entry_target_longitude.grid(row=19, column=0, columnspan=8)
entry_target_longitude.place(x=70, y=70, width=130, height=40)

label_font = ("SimHei", 16)  # 定义字体和大小
GPS_target_latitude = tk.Label(GPS_target_Frame, width=32, height=1, text="纬度", relief='groove', bd=5, font=label_font)
GPS_target_latitude.place(x=10, y=110, width=60, height=40) 
# 创建 Entry 控件并设置其值
# 创建一个 StringVar 对象
text_target_latitude = tk.StringVar()
# 设置 StringVar 对象的值
#text_target_latitude.set("34.79055")
label_font = ("SimHei", 16)  # 定义字体和大小
entry_target_latitude = tk.Entry(GPS_target_Frame, textvariable=text_target_latitude, width=32, relief='sunken', bd=5, font=label_font, justify="center")
entry_target_latitude.place(x=70, y=110, width=130, height=40)

GPS_map_Frame = tk.Frame(root, borderwidth=2, relief="sunken")
GPS_map_Frame.place(x=220, y=410, width=510, height=360)
# 创建Canvas控件
GPS_canvas = tk.Canvas(GPS_map_Frame, width=500, height=350)
GPS_canvas.place(x=0, y=0, width=505, height=355)
# 图片文件路径
image_path = 'GPS_map.png'  # 替换为你的图片文件路径
# 使用PhotoImage加载图片
image = tk.PhotoImage(file=image_path)
# 在Canvas上创建图像项，位置是(x坐标, y坐标)
GPS_canvas.create_image(250, 175, image=image)

def update_canvas_image(canvas, new_image_path):
    # 首先，获取Canvas上所有图像项的ID
    image_items = canvas.find_withtag('all')
    # 遍历所有图像项
    for item in image_items:
        # 如果是图像项，删除它
        if canvas.type(item) == 'image':
            canvas.delete(item)
    
    # 加载新的图片
    new_image = tk.PhotoImage(file=new_image_path)
    # 在Canvas上创建一个新的图像项
    canvas.create_image(250, 175, image=new_image)
    # 保存对PhotoImage对象的引用，防止垃圾回收
    canvas.image = new_image

def download_image(url, filename='downloaded_image.png'):
    try:
        # 发送HTTP请求获取图片
        response = requests.get(url)
        # 确保请求成功
        response.raise_for_status()

        # 检查Content-Type是否为image/png
        if 'image/png' in response.headers.get('Content-Type', ''):
            # 打开一个文件用于写入图片数据
            with open(filename, 'wb') as file:
                # 写入图片数据
                file.write(response.content)
        else:
            print(f"Content-Type is not image/png, got: {response.headers.get('Content-Type')}")
        # 调用函数更新Canvas上的图片
        update_canvas_image(GPS_canvas, 'downloaded_image.png')
        
    except requests.exceptions.HTTPError as e:
        # 处理HTTP错误
        print(f"HTTP error occurred: {e}")
    except requests.exceptions.RequestException as e:
        # 处理请求异常
        print(f"Error during requests to {url}: {e}")
    except IOError as e:
        # 处理文件写入错误
        print(f"File write error: {e}")

def update_la_lon_charts(longitude_value, latitude_value):
    # 确保传入的phi_value和theta_value是整数
    # 高德地图API生成的静态地图URL
    GPS_map = 'https://restapi.amap.com/v3/staticmap?location='+str(longitude_value)+','+str(latitude_value)+'&zoom=16&size=500*360&markers=mid,0xFF0000,A:'+str(longitude_value)+','+str(latitude_value)+'&key=16acab2904d1b1dadb49e66fcf99eef3'#;113.65325,34.79108
    print(GPS_map)
    download_image(GPS_map)

def on_longitude_or_latitude_changed(*args):
    # 获取当前值，可能需要异常处理来确保它们是有效的浮点数
    try:
        phi_zeros.fill(0)
        theta_zeros.fill(0)
        longitude_value = float(text_longitude.get())
        latitude_value = float(text_latitude.get())
        update_la_lon_charts(longitude_value, latitude_value)
    except ValueError:
        pass  # 或者其他适当的错误处理

text_longitude.trace("w", on_longitude_or_latitude_changed)
text_latitude.trace("w", on_longitude_or_latitude_changed)
#######################################################################################################################
info_Frame=tk.Frame(root, borderwidth=2, relief="sunken")
info_Frame.place(x=10, y=10, width=720, height=400) 
# 创建目标定位信息显示模块
#设置边框为'raised',大小10个像素“flat:无边框，sunken:凹陷，raised:凸起，groove:凹槽，ridge:脊线”
label_font = ("SimHei", 20,"bold")  # 定义字体和大小
Target_title = tk.Label(info_Frame, text="目标角度信息", relief='groove', bd=10, font=label_font)
Target_title['width'] = 45  # 设置标签宽度为36字符
Target_title['height'] = 2    # 设置标签高度为2行

Target_title.place(x=10, y=10, width=700, height=50)

label_font = ("SimHei", 16)  # 定义字体和大小
Target_MAC = tk.Label(info_Frame, width=8, height=1, text="目标MAC", relief='groove', bd=5, font=label_font)
Target_MAC.place(x=10, y=60, width=100, height=40)
# 创建 Entry 控件并设置其值
# 创建一个 StringVar 对象
text_mac = tk.StringVar()

label_font = ("SimHei", 16)  # 定义字体和大小
Target_type = tk.Label(info_Frame, width=8, height=1, text="生产厂家", relief='groove', bd=5, font=label_font)
Target_type.place(x=360, y=60, width=100, height=40)

# 创建 Entry 控件并设置其值
# 创建一个 StringVar 对象
text_type = tk.StringVar()
# 设置 StringVar 对象的值

label_font = ("SimHei", 16)  # 定义字体和大小
entry_type = tk.Entry(info_Frame, textvariable=text_type, width=7, relief='sunken', bd=4, font=label_font, justify="center")
entry_type.place(x=460, y=60, width=250, height=40)

label_font = ("SimHei", 16)  # 定义字体和大小
entry_mac = tk.Entry(info_Frame, textvariable=text_mac, width=18, relief='sunken', bd=5, font=label_font, justify="center")
entry_mac.place(x=110, y=60, width=250, height=40)

label_font = ("SimHei", 16)  # 定义字体和大小
Target_theta = tk.Label(info_Frame, width=6, height=1, text="俯仰角", relief='groove', bd=5, font=label_font)
Target_theta.place(x=10, y=100, width=100, height=40)
# 创建 Entry 控件并设置其值
# 创建一个 StringVar 对象
text_theta = tk.StringVar()


label_font = ("SimHei", 16)  # 定义字体和大小
entry_theta = tk.Entry(info_Frame, textvariable=text_theta, width=5, relief='sunken', bd=4, font=label_font, justify="center")
entry_theta.grid(row=2, column=22, columnspan=2)
entry_theta.place(x=110, y=100, width=250, height=40)
label_font = ("SimHei", 16)  # 定义字体和大小
Target_phi = tk.Label(info_Frame, width=6, height=1, text="方位角", relief='groove', bd=5, font=label_font)
Target_phi.place(x=360, y=100, width=100, height=40)
# 创建 Entry 控件并设置其值
# 创建一个 StringVar 对象
text_phi = tk.StringVar()

label_font = ("SimHei", 16)  # 定义字体和大小
entry_phi = tk.Entry(info_Frame, textvariable=text_phi, width=5, relief='sunken', bd=4, font=label_font, justify="center")
entry_phi.place(x=460, y=100, width=250, height=40)



# 创建一个全零的 NumPy 数组，例如 5x5 的二维数组
theta_zeros = np.zeros(91, dtype=int)
# 使用 numpy 的 linspace 函数，可以指定数组的长度
theta = np.linspace(0, 90, 91)

# 创建一个 Frame 作为图形的容器，并设置边框样式
theta_frame = Frame(info_Frame, relief="sunken", bd=5)  # 设置边框宽度和样式
theta_frame.place(x=10, y=140, width=350, height=250)

# 创建一个 Matplotlib 图形
# 设置字体属性
font_prop = FontProperties(family="SimHei", size=12)
# 设置 Matplotlib 图形的尺寸（宽度和高度，单位为英寸）
figsize_width, figsize_height = 3.5, 2.4
fig_theta, theta_chart = plt.subplots(figsize=(figsize_width, figsize_height))
theta_chart.plot(theta, theta_zeros)  # 绘制折线图
theta_chart.set_title("俯仰角度谱",fontproperties=font_prop)
theta_chart.set_ylim([-0.1, 1])
# 创建一个 Canvas 控件
canvas_theta = FigureCanvasTkAgg(fig_theta, master=theta_frame)  # `root` 是 Tkinter 的主窗口
canvas_theta.draw()
canvas_theta.get_tk_widget().grid(row=4, column=22, rowspan=7, columnspan=10,sticky='nsew')

# 创建一个全零的 NumPy 数组，例如 5x5 的二维数组
phi_zeros = np.zeros(91, dtype=int)
# 使用 numpy 的 linspace 函数，可以指定数组的长度
phi = np.linspace(0, 90, 91)

# 创建一个 Frame 作为图形的容器，并设置边框样式
phi_frame = Frame(info_Frame, relief="sunken", bd=5)  # 设置边框宽度和样式
phi_frame.place(x=360, y=140, width=350, height=250)
# 创建一个 Matplotlib 图形
# 设置字体属性
font_prop = FontProperties(family="SimHei", size=12)
# 设置 Matplotlib 图形的尺寸（宽度和高度，单位为英寸）
figsize_width, figsize_height = 3.5, 2.4
fig, phi_chart = plt.subplots(figsize=(figsize_width, figsize_height))
phi_chart.plot(phi, phi_zeros)  # 绘制折线图
phi_chart.set_title("方位角度谱",fontproperties=font_prop)
phi_chart.set_ylim([-0.1, 1])
# 创建一个 Canvas 控件
canvas_phi = FigureCanvasTkAgg(fig, master=phi_frame)  # `root` 是 Tkinter 的主窗口
canvas_phi.draw()
# 然后使用 place 方法来绝对定位
canvas_phi.get_tk_widget().grid(row=4, column=22, rowspan=7, columnspan=10,sticky='nsew')

def update_angle_charts(phi_value, theta_value):
    # 确保传入的phi_value和theta_value是整数
    phi_index = round(float(phi_value))
    theta_index = round(float(theta_value))

    # 更新方位角度谱
    phi_zeros[phi_index] = 1
    canvas_phi.figure.clf()
    ax_phi = canvas_phi.figure.add_subplot(111)
    ax_phi.plot(phi, phi_zeros)
    canvas_phi.draw()

    # 更新俯仰角度谱
    theta_zeros[theta_index] = 1
    canvas_theta.figure.clf()
    ax_theta = canvas_theta.figure.add_subplot(111)
    ax_theta.plot(theta, theta_zeros)
    canvas_theta.draw()

def on_phi_or_theta_changed(*args):
    # 获取当前值，可能需要异常处理来确保它们是有效的浮点数
    try:
        phi_zeros.fill(0)
        theta_zeros.fill(0)
        phi_value = float(text_phi.get())
        theta_value = float(text_theta.get())
        update_angle_charts(phi_value, theta_value)
    except ValueError:
        pass  # 或者其他适当的错误处理

text_phi.trace("w", on_phi_or_theta_changed)
text_theta.trace("w", on_phi_or_theta_changed)

# 关闭所有的图形
plt.close('all')    
# 启动事件循环
root.mainloop()

