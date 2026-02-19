import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
from tkinter import ttk
import os
import shutil
import threading
import sys
import datetime # [추가] 날짜/시간 사용
from PIL import Image, ImageFile, ImageTk
from ttkthemes import ThemedTk 

# --- 🛠️ 지연 로딩을 위한 전역 변수 ---
face_recognition = None
np = None

# --- 🛠️ 설정 ---
VERSION = "v4.0.0"
TOLERANCE = 0.5
ImageFile.LOAD_TRUNCATED_IMAGES = True

# 작업 표시줄 아이콘 분리 및 강제 적용 (Windows 전용)
try:
    import ctypes
    myappid = f'mOOnster.MoaPic.{VERSION}'
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
except Exception:
    pass

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

class PhotoSorterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Moa Pic - 모아픽") # [수정] 버전 정보 제거
        
        # [수정] 아이콘 제거됨

        
        # [수정] 높이를 760 -> 820으로 확장 (후원 UI 가림 문제 해결)
        self.root.geometry("600x820")
        self.root.resizable(False, False)
        self.root.configure(bg="#f5f6f7")
        
        # 자동 열기 옵션 변수
        self.auto_open_var = tk.BooleanVar(value=True)

        style = ttk.Style()
        style.configure("TLabel", font=("맑은 고딕", 10), background="#f5f6f7")
        style.configure("TButton", font=("맑은 고딕", 10, "bold"))
        style.configure("TLabelframe", background="#f5f6f7")
        style.configure("TLabelframe.Label", font=("맑은 고딕", 11, "bold"), background="#f5f6f7", foreground="#333")
        
        # [수정] UI 배치 순서 변경 (후원 UI가 잘리지 않도록)
        self.create_header_ui()
        self.create_guide_ui()    # [추가] 사용 가이드를 폴더 설정 위로 이동
        self.create_folder_select_ui()
        self.create_action_ui()
        self.create_donation_ui() # 하단 고정 UI 먼저 배치
        self.create_log_ui()      # 남은 공간 채우기


        # --- AI 모델 백그라운드 로딩 시작 ---
        self.start_loading_modules()

    def start_loading_modules(self):
        # [수정] 윈도우 제목 표시줄 색상 변경 (Windows 11, 일부 Windows 10 지원)
        self.root.update_idletasks() # HWND를 얻기 위해 업데이트 필요
        self.change_title_bar_color("#2c3e50")

        # [수정] 로딩 오버레이 화면 생성 (사용자가 확실히 인지하도록)
        self.loading_overlay = tk.Frame(self.root, bg="white")
        self.loading_overlay.place(relx=0, rely=0, relwidth=1, relheight=1)
        
        # [수정] 아이콘 제거됨
        tk.Label(self.loading_overlay, text="모아픽 (Moa Pic)", font=("맑은 고딕", 20, "bold"), bg="white", fg="#2c3e50").pack(pady=(250, 10))
        tk.Label(self.loading_overlay, text="AI 모델을 불러오는 중입니다...\n잠시만 기다려 주세요.", font=("맑은 고딕", 12), bg="white", fg="#7f8c8d").pack(pady=10)
        
        # 프로그레스바 (indeterminate)
        pb = ttk.Progressbar(self.loading_overlay, mode='indeterminate', length=300)
        pb.pack(pady=20)
        pb.start(10)

        self.root.config(cursor="wait") # 마우스 커서 대기 상태
        
        # 별도 스레드에서 import 실행
        threading.Thread(target=self._load_modules_thread, daemon=True).start()

    def change_title_bar_color(self, hex_color):
        """Windows API를 사용하여 제목 표시줄 색상 변경 (Windows 11 이상)"""
        try:
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            
            # 16진수 색상 코드를 정수로 변환 (RGB -> BGR 아님, COLORREF는 0x00BBGGRR)
            r = int(hex_color[1:3], 16)
            g = int(hex_color[3:5], 16)
            b = int(hex_color[5:7], 16)
            color = (b << 16) | (g << 8) | r
            
            # DWMWA_CAPTION_COLOR = 35
            # DWMWA_TEXT_COLOR = 36
            # Windows 11 빌드 22000 이상에서 지원
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(ctypes.c_int(color)), 4)
            
            # 텍스트 색상을 흰색으로 고정 (0xFFFFFF)
            text_color = 0xFFFFFF
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 36, ctypes.byref(ctypes.c_int(text_color)), 4)
            
        except Exception as e:
            # 지원하지 않는 윈도우 버전일 경우 무시
            pass

    def _load_modules_thread(self):
        global face_recognition, np
        try:
            import face_recognition as fr
            import numpy as n
            face_recognition = fr
            np = n
            # 로딩 완료 후 메인 스레드 UI 업데이트
            self.root.after(1000, self._on_modules_loaded) # 1초 정도 보여주고 전환 (너무 빠르면 번쩍임)
        except Exception as e:
            print(f"Module load error: {e}")
            self.root.after(0, lambda: messagebox.showerror("치명적 오류", f"필수 라이브러리 로딩 실패:\n{e}"))

    def _on_modules_loaded(self):
        # 로딩 오버레이 제거
        if hasattr(self, 'loading_overlay'):
            self.loading_overlay.destroy()
        
        self.log("✅ AI 모델 로딩 완료! 사진 정리를 시작할 수 있습니다.")
        self.btn_start.config(state="normal", text="🚀 사진 정리 시작하기")
        self.root.config(cursor="") # 마우스 커서 복구

    def create_header_ui(self):
        # [수정] 문의 메일 제거 (사용자 요청)

        # 타이틀 (여백 축소)
        frame = tk.Frame(self.root, pady=15, bg="white")
        frame.pack(fill="x", pady=(0, 5)) # 아래 여백 줄임
        
        # [수정] 설명만 간단하고 재미있게 (아이콘 제거)
        tk.Label(frame, text="뒤죽박죽 섞인 사진들, AI가 얼굴을 보고 쏙쏙 골라 모아드려요!", 
                 font=("맑은 고딕", 11, "bold"), bg="white", fg="#2c3e50").pack()

    def create_guide_ui(self):
        # [수정] 통일성 있는 색상 및 아이콘 사용 (어지럽지 않게)
        # 배경색: 흰색 또는 아주 연한 회색, 강조색: #3498db (파랑 계열)
        guide_frame = tk.LabelFrame(self.root, text="💡 사용 가이드", padx=15, pady=10, bg="white", bd=1, relief="solid", fg="#34495e", font=("맑은 고딕", 10, "bold"))
        guide_frame.pack(fill="x", padx=15, pady=(5, 5))

        # 공통 스타일 정의
        lbl_font = ("맑은 고딕", 9)
        bg_color = "white"
        
        # 1. 기준 사진 준비
        row1 = tk.Frame(guide_frame, bg=bg_color)
        row1.pack(fill="x", pady=2)
        tk.Label(row1, text="📁 기준 사진 준비", font=("맑은 고딕", 9, "bold"), bg=bg_color, fg="#2980b9").pack(side="left")
        tk.Label(row1, text=": 분류하고 싶은 사람들의 잘 나온 사진을 한 폴더에 모아주세요.", font=lbl_font, bg=bg_color).pack(side="left")

        # 2. 파일 이름 규칙 (상세 설명)
        row2 = tk.Frame(guide_frame, bg=bg_color)
        row2.pack(fill="x", pady=5)
        
        # 설명 텍스트 프레임
        desc_frame = tk.Frame(row2, bg=bg_color)
        desc_frame.pack(fill="x")

        tk.Label(desc_frame, text="🏷️ 파일 이름 규칙", font=("맑은 고딕", 9, "bold"), bg=bg_color, fg="#2980b9").pack(anchor="w")
        
        # Case 1: 사진이 한 장일 때
        tk.Label(desc_frame, text="• 사진이 한 장이면 편한 이름으로 저장하세요. (예: 박모아.jpg)", font=lbl_font, bg=bg_color).pack(anchor="w", padx=(15, 0))
        tk.Label(desc_frame, text="  👉 '박모아' 폴더가 생성됩니다.", font=("맑은 고딕", 8), bg=bg_color, fg="#7f8c8d").pack(anchor="w", padx=(30, 0))

        # Case 2: 여러 장일 때 (언더바 강조)
        row_multi = tk.Frame(desc_frame, bg=bg_color)
        row_multi.pack(anchor="w", padx=(15, 0), pady=(2, 0))
        
        tk.Label(row_multi, text="• 여러 장이면", font=lbl_font, bg=bg_color).pack(side="left")
        tk.Label(row_multi, text="이름_설명.jpg", font=("맑은 고딕", 9, "bold"), bg=bg_color, fg="#c0392b").pack(side="left")
        tk.Label(row_multi, text="로 언더바(_)를 넣어주세요.", font=lbl_font, bg=bg_color).pack(side="left")
        
        tk.Label(desc_frame, text="  👉 프로그램이 알아서 같은 이름끼리 폴더를 만듭니다.", font=("맑은 고딕", 8), bg=bg_color, fg="#7f8c8d").pack(anchor="w", padx=(30, 0))

        # 3. 폴더 선택
        row3 = tk.Frame(guide_frame, bg=bg_color)
        row3.pack(fill="x", pady=(5, 2))
        tk.Label(row3, text="📂 폴더 선택", font=("맑은 고딕", 9, "bold"), bg=bg_color, fg="#2980b9").pack(side="left")
        tk.Label(row3, text=": 위에서 만든 '기준 폴더'와 '정리할 폴더'를 선택하세요.", font=lbl_font, bg=bg_color).pack(side="left")

        # 구분선
        ttk.Separator(guide_frame, orient="horizontal").pack(fill="x", pady=8)

        # 하단 안내
        info_frame = tk.Frame(guide_frame, bg=bg_color)
        info_frame.pack(fill="x")
        
        tk.Label(info_frame, text="• 결과물은 '바탕화면\\MoaPic_시간' 폴더에 저장됩니다.", 
                 font=lbl_font, bg=bg_color, fg="#7f8c8d").pack(anchor="w")
        tk.Label(info_frame, text="• 사진은 '복사(Copy)' 되므로 원본은 안전합니다.", 
                 font=lbl_font, bg=bg_color, fg="#7f8c8d").pack(anchor="w")

    def create_folder_select_ui(self):
        # [수정] 폴더 설정 타이틀 제거 (text="")
        frame = ttk.LabelFrame(self.root, text="", padding=10)
        frame.pack(fill="x", padx=15, pady=5)

        # [수정] 라벨 명칭 변경 (인물 학습용 -> 얼굴 학습용)
        ttk.Label(frame, text="1. 기준 폴더 (얼굴 학습용)").pack(anchor="w")

        # Row 1 Frame
        row1 = tk.Frame(frame, bg="#f5f6f7")
        row1.pack(fill="x", pady=2)
        
        self.entry_known = ttk.Entry(row1)
        self.entry_known.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        # [수정] 버튼 단순화
        tk.Button(row1, text="📂 찾기", bg="#ecf0f1", fg="#2c3e50", font=("맑은 고딕", 9), relief="flat", bd=0,
                  command=lambda: self.select_folder(self.entry_known, is_source=False)).pack(side="right")

        # [수정] 라벨 명칭 변경
        ttk.Label(frame, text="2. 정리할 폴더 (뒤죽박죽)").pack(anchor="w", pady=(10, 0))
        
        # Row 2 Frame
        row2 = tk.Frame(frame, bg="#f5f6f7")
        row2.pack(fill="x", pady=2)
        
        self.entry_source = ttk.Entry(row2)
        self.entry_source.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        # [수정] 버튼 단순화
        tk.Button(row2, text="📂 찾기", bg="#ecf0f1", fg="#2c3e50", font=("맑은 고딕", 9), relief="flat", bd=0,
                  command=lambda: self.select_folder(self.entry_source, is_source=True)).pack(side="right")
    
    def create_action_ui(self):
        frame = tk.Frame(self.root, bg="#f5f6f7")
        frame.pack(fill="x", padx=20, pady=20)

        # [수정] 체크박스 텍스트 변경
        chk_open = ttk.Checkbutton(frame, text="완료 후 폴더 열기", variable=self.auto_open_var)
        chk_open.pack(pady=(0, 5))

        # [수정] 버튼 스타일 변경 (프로그램 색상 #2c3e50 적용)
        self.btn_start = tk.Button(frame, text="🚀 사진 정리 시작하기", command=self.show_preview_dialog,
                                   bg="#2c3e50", fg="white", font=("맑은 고딕", 11, "bold"), 
                                   relief="flat", cursor="hand2", activebackground="#34495e", activeforeground="white")
        self.btn_start.pack(fill="x", ipady=5)

    def create_log_ui(self):
        # [수정] "진행 상황" 프레임 테두리 및 타이틀 제거 (사용자 요청)
        frame = tk.Frame(self.root, bg="#f5f6f7") 
        frame.pack(fill="both", expand=True, padx=20, pady=5)

        self.progress = ttk.Progressbar(frame, orient="horizontal", mode="determinate")
        self.progress.pack(fill="x", pady=(0, 5))

        # [수정 2] 로그 창 높이를 줄여서 공간 확보 (6 -> 4)
        self.log_area = scrolledtext.ScrolledText(frame, height=4, state='disabled', font=("맑은 고딕", 9), relief="flat", bg="#ffffff")
        self.log_area.pack(fill="both", expand=True)

    def create_donation_ui(self):
        # [수정] 하단 레이아웃 변경 (왼쪽: 정보, 오른쪽: 후원 버튼) - ZigZag Pic 스타일
        # 배경색을 어두운 색(#2c3e50)으로 설정하여 구분감 부여
        frame = tk.Frame(self.root, bg="#2c3e50", pady=10, padx=15) 
        frame.pack(side="bottom", fill="x") # 하단 고정

        # 왼쪽: 프로그램 정보
        left_frame = tk.Frame(frame, bg="#2c3e50")
        left_frame.pack(side="left")

        # 버전 정보
        tk.Label(left_frame, text=f"Moa Pic {VERSION}", font=("맑은 고딕", 10, "bold"), bg="#2c3e50", fg="white", anchor="w").pack(anchor="w")
        # 제작자 정보
        tk.Label(left_frame, text="제작자 : mOOnster", font=("맑은 고딕", 8), bg="#2c3e50", fg="#bdc3c7", anchor="w").pack(anchor="w")

        # 오른쪽: 후원 버튼
        right_frame = tk.Frame(frame, bg="#2c3e50")
        right_frame.pack(side="right")

        # 버튼 (토스: 파랑, 카카오: 노랑)
        btn_toss = tk.Button(right_frame, text="토스 후원", bg="#3182F6", fg="white", 
                             font=("맑은 고딕", 9, "bold"), width=10, relief="flat",
                             activebackground="#2565C0", activeforeground="white", cursor="hand2",
                             command=lambda: self.show_qr_popup("toss.png", "토스 후원 QR"))
        btn_toss.pack(side="left", padx=5)

        btn_kakao = tk.Button(right_frame, text="카카오 후원", bg="#FEE500", fg="#191919", 
                              font=("맑은 고딕", 9, "bold"), width=10, relief="flat",
                              activebackground="#FDD835", activeforeground="black", cursor="hand2",
                              command=lambda: self.show_qr_popup("kakao.png", "카카오 후원 QR"))
        btn_kakao.pack(side="left", padx=5)

    def show_qr_popup(self, image_filename, title):
        real_path = resource_path(image_filename)

        if not os.path.exists(real_path):
            messagebox.showerror("오류", f"이미지 파일을 찾을 수 없습니다.\n({real_path})")
            return

        top = tk.Toplevel(self.root)
        top.title(title)
        top.geometry("400x500")
        top.configure(bg="white")

        try:
            img = Image.open(real_path)
            img = img.resize((350, 400), Image.LANCZOS)
            photo = ImageTk.PhotoImage(img)

            lbl_img = tk.Label(top, image=photo, bg="white")
            lbl_img.image = photo 
            lbl_img.pack(pady=20)
            
            tk.Label(top, text="스마트폰 카메라로 QR을 스캔해주세요!", font=("맑은 고딕", 11, "bold"), bg="white", fg="#333").pack(pady=5)

        except Exception as e:
            messagebox.showerror("오류", f"이미지를 여는 중 오류가 발생했습니다.\n{e}")
            top.destroy()

    # --- 기존 기능 ---
    def select_folder(self, entry_widget, is_source=False):
        path = filedialog.askdirectory()
        if path:
            # [추가] 이미지 유무 체크 및 안내 (정리할 사진 폴더인 경우만)
            if is_source:
                if not self.check_images_exist(path):
                    # 재선택 여부 확인
                    if self.show_no_images_dialog(path):
                        # "다시 선택하기"를 누른 경우 재귀 호출
                        self.select_folder(entry_widget, is_source=True)
                    return # 선택 취소 또는 재선택으로 이동했으므로 현재 값은 무시

            entry_widget.delete(0, tk.END)
            entry_widget.insert(0, path)

    def check_images_exist(self, folder_path):
        """폴더 내에 지원하는 이미지 파일이 있는지 확인"""
        try:
            valid_extensions = ('.jpg', '.jpeg', '.png', '.webp') # 대소문자 구분 없음 (endswith는 대소문자 구분하므로 lower() 처리 필요)
            for f in os.listdir(folder_path):
                if f.lower().endswith(valid_extensions):
                    return True
            return False
        except Exception:
            return False

    def show_no_images_dialog(self, path):
        """이미지가 없을 때 띄우는 커스텀 안내 팝업"""
        # 팝업창 생성
        top = tk.Toplevel(self.root)
        top.title("🔍 사진을 찾을 수 없어요!")
        top.geometry("400x320") # 크기 조절
        top.configure(bg="white")
        top.resizable(False, False)
        
        # [수정] 팝업 아이콘 제거됨
        
        # 모달 창으로 설정 (부모 창 제어 불가)
        top.transient(self.root)
        top.grab_set()

        # 내용 구성
        content_frame = tk.Frame(top, bg="white", padx=20, pady=20)
        content_frame.pack(fill="both", expand=True)

        tk.Label(content_frame, text="⚠️ 선택하신 폴더가 비어 있거나\n이미지 파일이 없습니다.", 
                 font=("맑은 고딕", 12, "bold"), bg="white", fg="#c0392b", justify="center").pack(pady=(10, 20))

        check_frame = tk.Frame(content_frame, bg="#f9f9f9", padx=15, pady=15, relief="solid", bd=1)
        check_frame.pack(fill="x")
        
        tk.Label(check_frame, text="체크해 보세요:", font=("맑은 고딕", 10, "bold"), bg="#f9f9f9", anchor="w").pack(fill="x", pady=(0, 5))
        tk.Label(check_frame, text="✔️ 사진이 실제로 들어있는 폴더가 맞나요?", font=("맑은 고딕", 10), bg="#f9f9f9", anchor="w").pack(fill="x")
        tk.Label(check_frame, text="✔️ 확장자가 .jpg, .png, .webp가 맞나요?", font=("맑은 고딕", 10), bg="#f9f9f9", anchor="w").pack(fill="x")

        # 버튼 영역
        btn_frame = tk.Frame(top, bg="white", pady=20)
        btn_frame.pack(side="bottom", fill="x")

        # 결과 값을 저장할 변수 (리스트를 사용하여 mutable하게 전달)
        result = [False]

        def on_retry():
            result[0] = True
            top.destroy()

        def on_cancel():
            result[0] = False
            top.destroy()

        tk.Button(btn_frame, text="취소", command=on_cancel, width=10, font=("맑은 고딕", 10)).pack(side="left", padx=20)
        tk.Button(btn_frame, text="📂 다시 선택하기", command=on_retry, bg="#3498db", fg="white", 
                  font=("맑은 고딕", 10, "bold"), width=15, relief="flat").pack(side="right", padx=20)

        # 창이 닫힐 때까지 대기
        self.root.wait_window(top)
        return result[0]

    def log(self, message):
        self.log_area.config(state='normal')
        self.log_area.insert(tk.END, message + "\n")
        self.log_area.see(tk.END)
        self.log_area.config(state='disabled')

    def load_image_optimized(self, path):
        try:
            with open(path, "rb") as f:
                img = Image.open(f).convert("RGB")
                width, height = img.size
                max_size = 1000
                if width > max_size or height > max_size:
                    ratio = min(max_size / width, max_size / height)
                    new_size = (int(width * ratio), int(height * ratio))
                    img = img.resize(new_size, Image.LANCZOS)
                return np.array(img)
        except:
            return None

    def show_preview_dialog(self):
        known_dir = self.entry_known.get()
        source_dir = self.entry_source.get()

        if not (known_dir and source_dir):
            messagebox.showwarning("경고", "폴더를 모두 선택해주세요!")
            return

        desktop_path = os.path.join(os.path.expanduser("~"), "Desktop")
        # [수정] 결과물 폴더명 변경: MoaPic_YYYYMMDD_HHMMSS
        now = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = os.path.join(desktop_path, f"MoaPic_{now}")

        # 간단 스캔
        try:
            source_files = [f for f in os.listdir(source_dir) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
            total_count = len(source_files)
            
            # [추가] 이미지가 없을 때 안내 메시지
            if total_count == 0:
                messagebox.showwarning("안내", "선택한 '정리할 사진 폴더'에 이미지 파일이 없습니다.\n경로를 다시 확인해주세요.")
                return

            if os.path.exists(known_dir):
                known_names = [os.path.splitext(f)[0].split("_")[0] for f in os.listdir(known_dir) 
                               if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
                known_names = sorted(list(set(known_names))) # 중복 제거 및 정렬
            else:
                known_names = []
        except Exception as e:
            messagebox.showerror("오류", f"폴더를 읽는 중 오류가 발생했습니다.\n{e}")
            return

        # 팝업창 생성
        top = tk.Toplevel(self.root)
        top.title("작업 요약 및 확인")
        top.geometry("400x500")
        top.configure(bg="white")
        top.resizable(False, False)
        
        # [수정] 팝업 아이콘 제거됨

        # 내용 표시
        tk.Label(top, text="📸 분석 결과 요약", font=("맑은 고딕", 14, "bold"), bg="white", fg="#2c3e50").pack(pady=20)

        info_frame = tk.Frame(top, bg="white", padx=20)
        info_frame.pack(fill="both", expand=True)

        tk.Label(info_frame, text=f"📂 정리할 사진: 총 {total_count}장", font=("맑은 고딕", 11), bg="white", anchor="w").pack(fill="x", pady=5)
        
        tk.Label(info_frame, text="👥 생성될 인물 폴더:", font=("맑은 고딕", 11), bg="white", anchor="w").pack(fill="x", pady=(10, 5))
        
        names_text = ", ".join(known_names) if known_names else "(없음 - 학습 이미지 필요)"
        names_lbl = tk.Label(info_frame, text=names_text, font=("맑은 고딕", 10), bg="#f0f0f0", fg="#333", wraplength=350, justify="left", padx=10, pady=10)
        names_lbl.pack(fill="x")

        tk.Label(info_frame, text="💾 저장 경로:", font=("맑은 고딕", 11), bg="white", anchor="w").pack(fill="x", pady=(15, 5))
        tk.Label(info_frame, text=output_dir, font=("맑은 고딕", 9), bg="#e8f6f3", fg="#00695c", wraplength=350, justify="left", padx=5, pady=5).pack(fill="x")

        # 버튼
        btn_frame = tk.Frame(top, bg="white", pady=20)
        btn_frame.pack(side="bottom", fill="x")

        def on_confirm():
            top.destroy()
            self.start_processing(known_dir, source_dir, output_dir)

        tk.Button(btn_frame, text="취소", command=top.destroy, width=10, font=("맑은 고딕", 10)).pack(side="left", padx=20)
        tk.Button(btn_frame, text="🚀 시작하기", command=on_confirm, bg="#3498db", fg="white", font=("맑은 고딕", 10, "bold"), width=15, relief="flat").pack(side="right", padx=20)


    def start_processing(self, known_dir, source_dir, output_dir):
        self.btn_start.config(state="disabled")
        self.progress['value'] = 0
        self.log("=== 작업을 시작합니다 ===")
        
        t = threading.Thread(target=self.process_photos, args=(known_dir, source_dir, output_dir))
        t.start()

    def process_photos(self, known_dir, source_dir, output_dir):
        try:
            self.log("Step 1. 기준 얼굴 학습 중...")
            known_encodings = []
            known_names = []
            
            if not os.path.exists(known_dir):
                self.log("❌ 기준 폴더가 없습니다.")
                return

            known_files = [f for f in os.listdir(known_dir) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
            
            for idx, filename in enumerate(known_files):
                pure_name = os.path.splitext(filename)[0].split("_")[0]
                filepath = os.path.join(known_dir, filename)
                
                image = self.load_image_optimized(filepath)
                if image is not None:
                    encs = face_recognition.face_encodings(image)
                    if encs:
                        known_encodings.append(encs[0])
                        known_names.append(pure_name)
                        self.log(f"  ✅ [학습] {pure_name}")
            
            self.log(f"👉 총 {len(known_names)}명 학습 완료!\n")

            if not known_names:
                self.log("❌ 학습된 얼굴이 없습니다.")
                self.btn_start.config(state="normal")
                return

            self.log(f"Step 2. 사진 복사 시작...")
            
            if not os.path.exists(output_dir):
                os.makedirs(output_dir)

            source_files = [f for f in os.listdir(source_dir) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
            total_files = len(source_files)
            
            if total_files == 0:
                self.log("⚠️ 정리할 사진이 없습니다.")
                self.btn_start.config(state="normal")
                return

            success_count = 0
            
            for i, filename in enumerate(source_files):
                progress_percent = (i + 1) / total_files * 100
                self.progress['value'] = progress_percent
                
                src_path = os.path.join(source_dir, filename)
                image = self.load_image_optimized(src_path)
                
                if image is None: continue

                target_folder = "미분류"
                locs = face_recognition.face_locations(image, number_of_times_to_upsample=0)
                encs = face_recognition.face_encodings(image, locs)
                
                matched_names = []
                for enc in encs:
                    matches = face_recognition.compare_faces(known_encodings, enc, tolerance=TOLERANCE)
                    dists = face_recognition.face_distance(known_encodings, enc)
                    
                    if len(dists) > 0:
                        best_idx = np.argmin(dists)
                        if matches[best_idx]:
                            matched_names.append(known_names[best_idx])
                
                if matched_names:
                    target_folder = max(set(matched_names), key=matched_names.count)
                    success_count += 1
                
                target_path = os.path.join(output_dir, target_folder)
                if not os.path.exists(target_path):
                    os.makedirs(target_path)
                
                try:
                    shutil.copy2(src_path, os.path.join(target_path, filename))
                    self.log(f"  🎁 {filename} -> {target_folder}")
                except Exception as e:
                    self.log(f"  ❌ 복사 실패: {filename}")

            self.log("\n" + "="*30)
            self.log(f"🎉 완료! 총 {total_files}장 중 {success_count}장 분류 성공.")
            messagebox.showinfo("완료", f"정리가 끝났습니다!\n바탕화면을 확인하세요.")

            if os.name == 'nt' and self.auto_open_var.get():
                os.startfile(output_dir)

        except Exception as e:
            self.log(f"\n❌ 오류: {e}")
            messagebox.showerror("오류", f"오류 발생: {e}")
        
        finally:
            self.btn_start.config(state="normal")

if __name__ == "__main__":
    root = ThemedTk(theme="arc")
    app = PhotoSorterApp(root)
    root.mainloop()