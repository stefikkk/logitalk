import os
import base64
import io
import threading
from socket import socket, AF_INET, SOCK_STREAM
from PIL import Image
from customtkinter import *
from tkinter import filedialog

HOST = 'localhost'
PORT = 8080


class ChatApp(CTk):
    def __init__(self):
        super().__init__()

        set_appearance_mode("dark")
        self.title("LogiTalk App")
        self.geometry("800x600")
        self.minsize(600, 400)
        self.username = "Гість"

        self.menu_width_min = 0
        self.menu_width_max = 200
        self.current_menu_width = self.menu_width_min
        self.is_show_menu = False

        # Layout config
        self.grid_columnconfigure(1, weight=1)  # chat column
        self.grid_rowconfigure(0, weight=1)  # chat field
        self.grid_rowconfigure(1, weight=0)  # input row

        # ========== MENU ==========
        self.menu_frame = CTkFrame(self)
        self.menu_frame.grid(row=0, column=0, rowspan=2, sticky="ns")
        self.menu_frame.grid_propagate(False)

        self.menu_button = CTkButton(self.menu_frame, text="▶️", width=30, command=self.toggle_menu)
        self.menu_button.pack(padx=5, pady=5, anchor="nw")

        self.nickname_label = CTkLabel(self.menu_frame, text=f"Ваш нікнейм:\n{self.username}", justify="center")

        # ========== CHAT ==========
        self.chat_field = CTkScrollableFrame(self)
        self.chat_field.grid(row=0, column=1, sticky="nsew", padx=5, pady=5)

        # ========== INPUT ==========
        input_frame = CTkFrame(self)
        input_frame.grid(row=1, column=1, sticky="ew", padx=5, pady=5)
        input_frame.grid_columnconfigure(0, weight=1)

        self.message_entry = CTkEntry(input_frame, placeholder_text="Введіть повідомлення")
        self.message_entry.grid(row=0, column=0, sticky="ew", padx=(0, 5))
        self.message_entry.bind("<Return>", self.on_enter)

        self.open_img_button = CTkButton(input_frame, text="📂", width=50, command=self.open_image)
        self.open_img_button.grid(row=0, column=1, padx=(0, 5))

        self.send_button = CTkButton(input_frame, text=">", width=50, command=self.send_message)
        self.send_button.grid(row=0, column=2)

        # SOCKET
        try:
            self.sock = socket(AF_INET, SOCK_STREAM)
            self.sock.connect((HOST, PORT))
            hello = f"TEXT@{self.username}@[SYSTEM] {self.username} приєднався(лась) до чату!\n"
            self.sock.send(hello.encode('utf-8'))
            threading.Thread(target=self.receive_message, daemon=True).start()
        except Exception as e:
            self.add_message(f"Не вдалося підключитися до сервера: {e}")

        self.grid_columnconfigure(0, minsize=self.menu_width_min)

    def toggle_menu(self):
        self.is_show_menu = not self.is_show_menu
        self.menu_button.configure(text="◀️" if self.is_show_menu else "▶️")
        self.animate_menu()

        for widget in self.menu_frame.winfo_children():
            if widget not in (self.menu_button, self.nickname_label):
                widget.destroy()

        if self.is_show_menu:
            self.nickname_label.configure(text=f"Ваш нікнейм:\n{self.username}")
            self.nickname_label.pack(pady=(40, 10))
            self.label = CTkLabel(self.menu_frame, text="Імʼя")
            self.label.pack(pady=(30, 5))
            self.entry = CTkEntry(self.menu_frame, placeholder_text="Ваш нік...")
            self.entry.pack(pady=5, padx=10)
            self.save_button = CTkButton(self.menu_frame, text="Зберегти", command=self.save_name)
            self.save_button.pack(pady=5)
        else:
            self.nickname_label.pack_forget()

    def animate_menu(self):
        if self.is_show_menu and self.current_menu_width < self.menu_width_max:
            self.current_menu_width += 10
            self.grid_columnconfigure(0, minsize=self.current_menu_width)
            self.after(10, self.animate_menu)
        elif not self.is_show_menu and self.current_menu_width > self.menu_width_min:
            self.current_menu_width -= 10
            self.grid_columnconfigure(0, minsize=self.current_menu_width)
            self.after(10, self.animate_menu)

    def add_message(self, message, img=None):
        wraplength = self.winfo_width() - self.current_menu_width - 100
        frame = CTkFrame(self.chat_field, fg_color="#333333")
        frame.pack(pady=5, padx=10, anchor='w')

        if img:
            label = CTkLabel(frame, text=message, image=img, compound="top", wraplength=wraplength)
        else:
            label = CTkLabel(frame, text=message, wraplength=wraplength)

        label.pack(padx=10, pady=5)

    def send_message(self):
        message = self.message_entry.get()
        if message:
            self.add_message(f"{self.username}: {message}")
            data = f"TEXT@{self.username}@{message}\n"
            try:
                self.sock.sendall(data.encode())
            except:
                pass
        self.message_entry.delete(0, END)

    def receive_message(self):
        buffer = ""
        while True:
            try:
                chunk = self.sock.recv(4096)
                if not chunk:
                    break
                buffer += chunk.decode('utf-8', errors='ignore')
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    self.handle_line(line.strip())
            except:
                break
        self.sock.close()

    def handle_line(self, line):
        if not line:
            return
        parts = line.split("@", 3)
        msg_type = parts[0]

        if msg_type == "TEXT" and len(parts) >= 3:
            author, message = parts[1], parts[2]
            self.add_message(f"{author}: {message}")
        elif msg_type == "IMAGE" and len(parts) >= 4:
            author, filename, b64_img = parts[1], parts[2], parts[3]
            try:
                img_data = base64.b64decode(b64_img)
                pil_img = Image.open(io.BytesIO(img_data))
                ctk_img = CTkImage(pil_img, size=(300, 300))
                self.add_message(f"{author} надіслав(ла) зображення:", img=ctk_img)
            except Exception as e:
                self.add_message(f"Помилка зображення: {e}")
        else:
            self.add_message(line)

    def open_image(self):
        file_name = filedialog.askopenfilename()
        if not file_name:
            return
        try:
            with open(file_name, "rb") as f:
                raw = f.read()
            b64_data = base64.b64encode(raw).decode()
            short_name = os.path.basename(file_name)
            data = f"IMAGE@{self.username}@{short_name}@{b64_data}\n"
            self.sock.sendall(data.encode())
            img = CTkImage(light_image=Image.open(file_name), size=(300, 300))
            self.add_message(f"Ви надіслали зображення:", img)
        except Exception as e:
            self.add_message(f"Не вдалося надіслати зображення: {e}")

    def save_name(self):
        new_name = self.entry.get().strip()
        if new_name:
            self.username = new_name
            self.nickname_label.configure(text=f"Ваш нікнейм:\n{self.username}")
            self.add_message(f"Ваш новий нік: {self.username}")

    def on_enter(self, event):
        self.send_message()


if __name__ == "__main__":
    app = ChatApp()
    app.mainloop()
