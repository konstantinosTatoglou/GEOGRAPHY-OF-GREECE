# Εισαγωγή των απαραίτητων βιβλιοθηκών για το γραφικό περιβάλλον και τις λειτουργίες της εφαρμογής
import tkinter as tk
from tkinter import ttk, messagebox
from tests import easy_tests, medium_tests, hard_tests # Ερωτήσεις του quiz ανά επίπεδο δυσκολίας
import random
import csv
import os
from datetime import datetime
from fuzzy_logic import classify_user # Συνάρτηση ταξινόμησης του χρήστη με ασαφή λογική
import time
import pygame # Βιβλιοθήκη για ήχους
from PIL import Image, ImageTk # Εμφάνιση εικόνων
import vlc # Αναπαραγωγή βίντεο
import sys
import fitz # Ανάγνωση PDF (PyMuPDF)
import io
import unicodedata



class PDFViewerWindow:
    def __init__(self, parent, file_path, title="PDF Viewer", width=1200, height=850, bg="#ffffcc"):
        self.parent = parent
        self.file_path = file_path
        self.zoom_factor = 1.46
        self.images = []  # για να μην garbage-collectάρονται
        self.completed = False

        # Δημιουργία παραθύρου
        self.window = tk.Toplevel(parent)
        self.window.title(title)
        self.window.configure(bg=bg)
        self.center_window(self.window, width, height)

        # Zoom controls
        zoom_frame = tk.Frame(self.window, bg=bg)
        zoom_frame.pack(side="top", pady=10)

        ttk.Button(zoom_frame, text="Zoom In ➕", command=lambda: self.adjust_zoom(0.5)).pack(side=tk.LEFT, padx=10)
        ttk.Button(zoom_frame, text="Zoom Out ➖", command=lambda: self.adjust_zoom(-0.5)).pack(side=tk.LEFT, padx=10)

        # Canvas + scrollbar
        self.canvas = tk.Canvas(self.window, bg="#ffffff")
        self.scrollbar = ttk.Scrollbar(self.window, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = tk.Frame(self.canvas, bg="#ffffff")

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        # Bindings για Ctrl + scroll
        self._bind_zoom_events()

        # Κλείσιμο
        self.window.protocol("WM_DELETE_WINDOW", self.on_close)
        self.window.transient(parent)
        self.window.grab_set()

        # Φορτώνει αρχικά
        self.render_pdf_pages()

    def center_window(self, win, w, h):
        win.update_idletasks()
        screen_w = win.winfo_screenwidth()
        screen_h = win.winfo_screenheight()
        x = (screen_w // 2) - (w // 2)
        y = (screen_h // 2) - (h // 2)
        win.geometry(f"{w}x{h}+{x}+{y}")

    def _bind_zoom_events(self):
        self.canvas.bind_all("<MouseWheel>", self._on_ctrl_wheel)
        self.canvas.bind_all("<Button-4>", self._on_ctrl_wheel)
        self.canvas.bind_all("<Button-5>", self._on_ctrl_wheel)

    def _unbind_zoom_events(self):
        self.canvas.unbind_all("<MouseWheel>")
        self.canvas.unbind_all("<Button-4>")
        self.canvas.unbind_all("<Button-5>")

    def _on_ctrl_wheel(self, event):
        if event.state & 0x0004:  # Ctrl πατημένο
            if hasattr(event, "delta") and event.delta:
                if event.delta > 0:
                    self.adjust_zoom(0.5)
                elif event.delta < 0:
                    self.adjust_zoom(-0.5)
            else:
                if event.num == 4:
                    self.adjust_zoom(0.5)
                elif event.num == 5:
                    self.adjust_zoom(-0.5)

    def adjust_zoom(self, delta):
        self.zoom_factor = max(0.5, min(5.0, self.zoom_factor + delta))
        self.render_pdf_pages()

    def render_pdf_pages(self):
        try:
            doc = fitz.open(self.file_path)
        except Exception as e:
            messagebox.showerror("Σφάλμα", f"Αδυναμία ανοίγματος PDF: {e}")
            return

        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
        self.images.clear()

        matrix = fitz.Matrix(self.zoom_factor, self.zoom_factor)
        for page_num in range(len(doc)):
            try:
                page = doc.load_page(page_num)
                pix = page.get_pixmap(matrix=matrix)
                img_data = pix.tobytes("png")
                image = Image.open(io.BytesIO(img_data))
                photo = ImageTk.PhotoImage(image)
                self.images.append(photo)
                label = tk.Label(self.scrollable_frame, image=photo, bg="#ffffff")
                label.pack(pady=10)
            except Exception as e:
                print(f"Σφάλμα στη σελίδα {page_num}: {e}")

    def on_close(self):
        self.completed = True
        self._unbind_zoom_events()
        self.window.destroy()


class AudioPDFViewerWindow:
    def __init__(self, parent, pdf_path, mp3_path, title="PDF & Audio", width=1200, height=850, bg="#ffffcc"):
        self.parent = parent
        self.pdf_path = pdf_path
        self.mp3_path = mp3_path
        self.zoom_factor = 1.46
        self.images = []
        self.completed = False
        self.is_playing = False
        self.is_paused = False

        # Παράθυρο
        self.window = tk.Toplevel(parent)
        self.window.title(title)
        self.window.configure(bg=bg)
        # Υποθέτω ότι υπάρχει μέθοδος center_window στο parent ή επαναλαμβάνεις παρόμοιο:
        if hasattr(parent, "center_window"):
            parent.center_window(self.window, width, height)
        else:
            self.center_window(self.window, width, height)

        # Top frame για ήχο και zoom
        top_frame = tk.Frame(self.window, bg=bg)
        top_frame.pack(fill="x", pady=10)

        controls_frame = tk.Frame(top_frame, bg=bg)
        controls_frame.pack(anchor="center")

        # Ήχος
        try:
            pygame.mixer.music.load(self.mp3_path)
        except Exception as e:
            messagebox.showerror("Σφάλμα", f"Πρόβλημα με το αρχείο MP3: {e}")
            self.audio_available = False
        else:
            self.audio_available = True

        def toggle_music():
            if not self.audio_available:
                return
            if not self.is_playing:
                if self.is_paused:
                    pygame.mixer.music.unpause()
                else:
                    pygame.mixer.music.play()
                play_button.config(text="Pause ⏸️")
                self.is_playing = True
            else:
                pygame.mixer.music.pause()
                play_button.config(text="Play ▶️")
                self.is_playing = False
                self.is_paused = True

        play_button = ttk.Button(controls_frame, text="Play ▶️", command=toggle_music)
        play_button.pack(side=tk.LEFT, padx=10)

        # Zoom buttons
        ttk.Button(controls_frame, text="Zoom In ➕", command=lambda: self.adjust_zoom(0.5)).pack(side=tk.LEFT, padx=10)
        ttk.Button(controls_frame, text="Zoom Out ➖", command=lambda: self.adjust_zoom(-0.5)).pack(side=tk.LEFT, padx=10)

        # Canvas για PDF
        self.canvas = tk.Canvas(self.window, bg="#ffffff")
        self.scrollbar = ttk.Scrollbar(self.window, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = tk.Frame(self.canvas, bg="#ffffff")

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        # Bindings για zoom με Ctrl+ροδέλα
        self._bind_zoom_events()

        # Κλείσιμο
        self.window.protocol("WM_DELETE_WINDOW", self.on_close)
        self.window.transient(parent)
        self.window.grab_set()

        # Αρχική απόδοση PDF
        self.render_pdf()

    def center_window(self, win, w, h):
        win.update_idletasks()
        screen_w = win.winfo_screenwidth()
        screen_h = win.winfo_screenheight()
        x = (screen_w // 2) - (w // 2)
        y = (screen_h // 2) - (h // 2)
        win.geometry(f"{w}x{h}+{x}+{y}")

    def _bind_zoom_events(self):
        self.canvas.bind_all("<MouseWheel>", self._on_ctrl_wheel)
        self.canvas.bind_all("<Button-4>", self._on_ctrl_wheel)
        self.canvas.bind_all("<Button-5>", self._on_ctrl_wheel)

    def _unbind_zoom_events(self):
        self.canvas.unbind_all("<MouseWheel>")
        self.canvas.unbind_all("<Button-4>")
        self.canvas.unbind_all("<Button-5>")

    def _on_ctrl_wheel(self, event):
        if event.state & 0x0004:
            if hasattr(event, "delta") and event.delta:
                if event.delta > 0:
                    self.adjust_zoom(0.5)
                elif event.delta < 0:
                    self.adjust_zoom(-0.5)
            else:
                if event.num == 4:
                    self.adjust_zoom(0.5)
                elif event.num == 5:
                    self.adjust_zoom(-0.5)

    def adjust_zoom(self, delta):
        self.zoom_factor = max(0.5, min(5.0, self.zoom_factor + delta))
        self.render_pdf()

    def render_pdf(self):
        try:
            doc = fitz.open(self.pdf_path)
        except FileNotFoundError:
            tk.Label(self.scrollable_frame, text="Το αρχείο PDF δεν βρέθηκε.",
                     font=("Helvetica", 14), fg="red").pack()
            return
        except Exception as e:
            tk.Label(self.scrollable_frame, text=f"Σφάλμα: {e}",
                     font=("Helvetica", 14), fg="red").pack()
            return

        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
        self.images.clear()

        matrix = fitz.Matrix(self.zoom_factor, self.zoom_factor)
        for page_num in range(len(doc)):
            try:
                page = doc.load_page(page_num)
                pix = page.get_pixmap(matrix=matrix)
                img_data = pix.tobytes("png")
                image = Image.open(io.BytesIO(img_data))
                photo = ImageTk.PhotoImage(image)
                self.images.append(photo)
                label = tk.Label(self.scrollable_frame, image=photo, bg="#ffffff")
                label.pack(pady=10)
            except Exception as e:
                print(f"Σφάλμα στη σελίδα {page_num}: {e}")

    def on_close(self):
        if self.audio_available:
            pygame.mixer.music.stop()
        self._unbind_zoom_events()
        self.completed = True
        self.window.destroy()



class VideoPlayerWindow:
    def __init__(self, parent, video_path, title="Video Player", width=1200, height=850, bg="#ffffcc"):
        self.parent = parent
        self.video_path = video_path
        self.is_playing = False
        self.completed = False

        # Παράθυρο
        self.window = tk.Toplevel(parent)
        self.window.title(title)
        self.window.configure(bg=bg)
        if hasattr(parent, "center_window"):
            parent.center_window(self.window, width, height)
        else:
            self.center_window(self.window, width, height)

        # VLC player
        self.instance = vlc.Instance()
        self.player = self.instance.media_player_new()
        media = self.instance.media_new(self.video_path)
        self.player.set_media(media)

        # Πλαίσιο για εμφάνιση
        self.player_frame = tk.Frame(self.window, bg=bg)
        self.player_frame.pack(expand=True, fill="both")

        # Σύνδεση σε HWND αν είναι Windows
        self.window.update_idletasks()
        if sys.platform == "win32":
            self.player.set_hwnd(self.player_frame.winfo_id())
        else:
            # Σε Linux/macOS μπορεί να χρειαστεί άλλο handle (πχ set_xwindow)
            try:
                self.player.set_xwindow(self.player_frame.winfo_id())
            except AttributeError:
                pass  # ανάλογα με την έκδοση του VLC

        # Κουμπί play/pause
        control_frame = tk.Frame(self.window, bg=bg)
        control_frame.pack(pady=10)
        self.play_btn = ttk.Button(control_frame, text="Play ▶️", command=self.toggle_pause)
        self.play_btn.pack(side=tk.LEFT, padx=10)

        # Ξεκινάει αυτόματα
        self.player.play()
        self.is_playing = True
        self.play_btn.config(text="Pause ⏸️")

        # Κλείσιμο
        self.window.protocol("WM_DELETE_WINDOW", self.on_close)
        self.window.transient(parent)
        self.window.grab_set()

    def toggle_pause(self):
        if self.is_playing:
            self.player.pause()
            self.play_btn.config(text="Play ▶️")
            self.is_playing = False
        else:
            self.player.play()
            self.play_btn.config(text="Pause ⏸️")
            self.is_playing = True

    def on_close(self):
        self.player.stop()
        self.completed = True
        self.window.destroy()

    def center_window(self, win, w, h):
        win.update_idletasks()
        screen_w = win.winfo_screenwidth()
        screen_h = win.winfo_screenheight()
        x = (screen_w // 2) - (w // 2)
        y = (screen_h // 2) - (h // 2)
        win.geometry(f"{w}x{h}+{x}+{y}")






class QuizScreen:
    def __init__(self, root, app):
        self.root = root
        self.default_width, self.default_height = 1200, 850

        def set_root_size(w, h, center=True):
            self.root.geometry(f"{w}x{h}")
            if center:
                self.root.update_idletasks()
                sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
                x, y = (sw - w) // 2, (sh - h) // 2
                self.root.geometry(f"{w}x{h}+{x}+{y}")

        self.set_root_size = set_root_size
        self.username = tk.StringVar()
        self.satisfaction = tk.StringVar()
        self.recommendations = tk.StringVar()
        self.score = 0
        self.answers = []
        self.total_questions = 14
        self.tests = []
        self.current_test = 0
        self.total_time = 0
        pygame.mixer.init()
        self.correct_sound = pygame.mixer.Sound("correct-156911.mp3")
        self.wrong_sound = pygame.mixer.Sound("wrong-answer-129254.mp3")
        self.error_sound = pygame.mixer.Sound("error-8-206492.mp3")
        self.create_welcome_screen()
        self.app = app
        self.wm_delete = self.root.protocol("WM_DELETE_WINDOW", self.on_close)



    def create_welcome_screen(self):
        self.clear_screen()
        style = ttk.Style()
        style.configure("Custom.TButton", font=("Helvetica", 14))
        tk.Label(self.root, text="Εισάγετε το ονοματεπώνυμό σας:", fg="blue", bg="#ffffcc", font=("Helvetica", 20)).pack(pady=20)
        tk.Entry(self.root, textvariable=self.username, font=("Helvetica", 14), width=40).pack(pady=20)
        ttk.Button(self.root, text="Έναρξη", command=self.start_quiz, style="Custom.TButton").pack(pady=20)

        globe_image = Image.open("globe.png").resize((300, 300))
        globe_photo = ImageTk.PhotoImage(globe_image)
        tk.Label(self.root, image=globe_photo, bg="#ffffcc").pack(pady=20)
        self.globe_photo = globe_photo


    def start_quiz(self):
        if not self.username.get():
            pygame.mixer.Sound.play(self.error_sound)
            messagebox.showwarning("Input Error", "Παρακαλώ, εισάγετε το ονοματεπώνυμό σας.")
            return
        if hasattr(self, 'reset_quiz_state'):
            self.reset_quiz_state()
        self.set_root_size(self.default_width, self.default_height)
        self.tests = self.select_random_tests()
        self.create_quiz_screen()
        self.load_question()

    def create_quiz_screen(self):
        # Καθαρισμός προηγούμενων widgets από την οθόνη
        self.clear_screen()
        # Πλαίσιο προόδου (ερώτηση + progress bar)
        progress_frame = tk.Frame(self.root, bg="#ffffcc")
        progress_frame.pack(pady=10)

        # Εμφάνιση αριθμού τρέχουσας ερώτησης
        self.question_number_label = tk.Label(progress_frame, text=f"Ερώτηση: 1/{self.total_questions}",
                                              font=("Helvetica", 14), bg="#ffffcc", fg="black") # Ενημερώνεται σε κάθε ερώτηση
        self.question_number_label.pack(side=tk.LEFT, padx=10)

        # Μπάρα προόδου βασισμένη στο πλήθος ερωτήσεων
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var, maximum=self.total_questions)
        self.progress_bar.pack(side=tk.LEFT, fill=tk.X, expand=True)

        style = ttk.Style()
        style.configure("Next.TButton",
                        font=("Helvetica", 14),
                        padding=10)
        self.question_frame = tk.Frame(self.root)
        self.question_frame.pack(pady=20)

        # Το πεδίο της ερώτησης – τύπου Text για δυνατότητα αναδίπλωσης
        self.question_label = tk.Text(self.question_frame, wrap="word", height=4, width=60, font=("Helvetica", 14) , bg = "#ccffff")
        self.question_label.pack()

        self.selected_option = tk.StringVar() # Επιλογή χρήστη

        # Πλαίσιο για τα κουμπιά επιλογών
        self.options_frame = tk.Frame(self.root, bg="#c4e4ed")
        self.options_frame.pack(pady=20)

        self.radio_buttons = [] # Λίστα για εύκολη πρόσβαση/ενημέρωση επιλογών
        for i in range(4):
            radio_button = ttk.Radiobutton(self.options_frame, text="", variable=self.selected_option, value="" )
            radio_button.config(style="Custom.TRadiobutton")
            radio_button.grid(row=i // 2, column=i % 2, padx=80, pady=40)
            self.radio_buttons.append(radio_button)

        # Ορισμός στυλ για τα RadioButtons
        style = ttk.Style()
        style.configure("Custom.TRadiobutton", font=("Helvetica", 14), background="#c4e4ed")
        self.next_button = ttk.Button(self.root, text="Next", command=self.next_question, style="Next.TButton")

        self.next_button.pack(pady=20)

        self.correct_answers_label = tk.Label(self.root, text=f"Σωστές Απαντήσεις: {self.score}",
                                              font=("Helvetica", 16), bg="#ffffcc", fg="green")
        self.correct_answers_label.pack(pady=10)

        # Ετικέτα χρονομέτρου
        self.timer_label = tk.Label(self.root, text="Χρόνος: 0.00s", font=("Helvetica", 14), bg="#ffffcc", fg="blue")
        self.timer_label.pack(pady=10)

        self.timer_start_time = time.time() # Αποθήκευση χρόνου έναρξης
        self.update_timer() # Ενημέρωση εμφάνισης χρόνου σε πραγματικό χρόνο

    def update_timer(self):
        # Ενημερώνει τον χρόνο για την τρέχουσα ερώτηση, αν το widget υπάρχει ακόμα.
        if hasattr(self, 'timer_label') and self.timer_label.winfo_exists():
            elapsed_time = time.time() - self.timer_start_time
            self.timer_label.config(text=f"Χρόνος: {elapsed_time:.2f}s")
            self.timer_job = self.root.after(100, self.update_timer)  # Ενημέρωση κάθε 100ms
        else:
            # Αν το label δεν υπάρχει, ακυρώνουμε το χρονόμετρο
            if hasattr(self, 'timer_job'):
                self.root.after_cancel(self.timer_job)

    def select_random_tests(self):

        self.selected_easy_tests = random.sample(easy_tests, 2) #  Επιλογή 2 τυχαίων ερωτήσεων από τις εύκολες
        self.selected_medium_tests = random.sample(medium_tests, 2) #  Επιλογή 2 τυχαίων ερωτήσεων από τις μεσαίες
        self.selected_hard_tests = random.sample(hard_tests, 2) #  Επιλογή 2 τυχαίων ερωτήσεων από τις δύσκολες
        # Συνολική λίστα: 2 εύκολες + 2 μεσαίες + 2 δύσκολες
        selected_tests = self.selected_easy_tests + self.selected_medium_tests + self.selected_hard_tests
        # Τυχαία αναδιάταξη της σειράς εμφάνισης των ερωτήσεων
        random.shuffle(selected_tests)
        return selected_tests

    def load_question(self):
        #  Αν υπάρχουν ακόμα ερωτήσεις για προβολή
        if self.current_test < len(self.tests):
            test = self.tests[self.current_test] # Παίρνει την τρέχουσα ερώτηση
            self.progress_var.set(self.current_test + 1) # Ενημέρωση της μπάρας προόδου
            self.question_label.config(state=tk.NORMAL) # Ενεργοποίηση του Text για εισαγωγή νέου κειμένου
            self.question_label.delete(1.0, tk.END) # Καθαρισμός προηγούμενης ερώτησης
            self.question_label.insert(tk.END, f"\n{test['question']}") # Εισαγωγή νέου κειμένου ερώτησης
            self.question_label.config(state=tk.DISABLED) # Επαναφορά του Text σε κατάσταση μόνο-ανάγνωσης
            self.selected_option.set("") # Καθαρισμός προηγούμενης επιλογής
            self.start_time = time.time() # Αποθηκεύει την ώρα έναρξης απάντησης

            for i, option in enumerate(test["options"]):
                # Αντιστοίχιση κειμένου και τιμής σε κάθε radio button
                self.radio_buttons[i].config(text=option, value=option)
        else:
            # Αν έχουν απαντηθεί όλες οι ερωτήσεις, μεταβαίνει στην τελική ερώτηση ικανοποίησης
            self.show_satisfaction_question()

    def next_question(self):
        if self.current_test < self.total_questions:  #  Έλεγχος ορίου ερωτήσεων (ώστε να μην ξεπεράσουμε το σύνολο)
            selected_option = self.selected_option.get()

            # Έλεγχος αν ΔΕΝ επιλέχθηκε απάντηση (είναι κενό "")
            if not selected_option:
                #  Εμφάνιση προειδοποίησης για μη επιλογή απάντησης
                messagebox.showwarning("Προσοχή", "Παρακαλώ επιλέξτε μια απάντηση πριν προχωρήσετε.")
                return  # Σταματά τη μέθοδο εδώ, δεν προχωρά σε επόμενη ερώτηση

            end_time = time.time()
            time_taken = end_time - self.start_time # Υπολογισμός διάρκειας απάντησης
            self.total_time += time_taken # Συσσώρευση συνολικού χρόνου

            test = self.tests[self.current_test]
            selected_option = self.selected_option.get()

            # Εμφάνιση μηνύματος και αλλαγή χρώματος βάσει απάντησης
            if selected_option == test["answer"]:
                self.score += 1
                # Ενημέρωση εμφανιζόμενης βαθμολογίας
                self.correct_answers_label.config(text=f"Σωστές Απαντήσεις: {self.score}")  # Άμεση ενημέρωση
                self.root.update_idletasks()  # Αναγκάζουμε το UI να ανανεωθεί αμέσως
                # Εφέ επιβεβαίωσης
                self.flash_screen("green", "Σωστό")  # Πράσινο με μήνυμα "Σωστό"
                pygame.mixer.Sound.play(self.correct_sound)
            else:
                self.flash_screen("red", "Λάθος")  # Κόκκινο με μήνυμα "Λάθος"
                pygame.mixer.Sound.play(self.wrong_sound)


            self.question_number_label.config(text=f"Ερώτηση: {self.current_test + 2}/{self.total_questions}")

            self.answers.append({
                "question": test["question"], # Ερώτηση
                "selected_option": selected_option, # Επιλογή που έδωσε ο χρήστης
                "correct_option": test["answer"], # Σωστή επιλογή
                "time_taken": time_taken # Χρόνος που χρειάστηκε ο χρήστης
            })


            self.timer_start_time = time.time()


            self.current_test += 1


            if self.current_test == 6:
                self.determine_user_level()
            self.load_question()

    def flash_screen(self, color, message):
        # Αλλαγή φόντου προσωρινά με μήνυμα
        original_color = self.root.cget("bg")
        self.root.config(bg=color)


        message_label = tk.Label(
            self.root,
            text=message,
            font=("Helvetica", 20, "bold"),
            bg=color,
            fg="white"
        )
        message_label.pack(pady=20)


        self.root.after(500, lambda: (
            self.root.config(bg=original_color),
            message_label.destroy()
        ))


    def determine_user_level(self):
        #  Κλήση της fuzzy συνάρτησης (από το fuzzy logic μοντέλο) με είσοδο το score και τον συνολικό χρόνο
        # Επιστρέφει το επίπεδο του χρήστη ("low", "medium", "high") και αναλυτικούς λόγους (dict με βαθμούς συμμετοχής)
        user_level, reasons = classify_user(self.score, self.total_time)
        #  Δημιουργία αναλυτικού μηνύματος αιτιολόγησης με τα μέλη των fuzzy sets
        #  Συμμετοχή του score σε κάθε επίπεδο
        #  Συμμετοχή του χρόνου σε κάθε fuzzy χρονικό επίπεδο
        #  Τελικός αριθμητικός βαθμός fuzzy κατάταξης
        reasons_message = (f"\nScore βαθμοί συμμετοχής: low={reasons['score']['low']:.2f}, "
                           f"medium={reasons['score']['medium']:.2f}, high={reasons['score']['high']:.2f}\n\n"
                           f"Time βαθμοί συμμετοχής: short={reasons['time']['short']:.2f}, "
                           f"medium={reasons['time']['medium']:.2f}, long={reasons['time']['long']:.2f}\n\n"
                           f"\nLevel τελικός βαθμός: {reasons['final_level']:.2f}")

        if user_level == 'low':
            # Επιλογή υπολοίπων εύκολων ερωτήσεων (όχι αυτών που ήδη δόθηκαν)
            remaining_tests = [test for test in easy_tests if test not in self.selected_easy_tests]
            message = "Καταταχθήκατε στο επίπεδο 'Low'.\nΣυνεχίζετε σε αυτό το επίπεδο."
        elif user_level == 'medium':
            remaining_tests = [test for test in medium_tests if test not in self.selected_medium_tests]
            message = "Καταταχθήκατε στο επίπεδο 'Medium'.\nΣυνεχίζετε σε αυτό το επίπεδο."
        else:
            remaining_tests = [test for test in hard_tests if test not in self.selected_hard_tests]
            message = "Καταταχθήκατε στο επίπεδο 'High'.\nΣυνεχίζετε σε αυτό το επίπεδο."

            #  Παρουσίαση μηνύματος fuzzy reasoning στον χρήστη
        self.show_custom_messagebox(
            "Κατάταξη χρήστη",  # Τίτλος παραθύρου
            message,  # Γραπτό μήνυμα"
            reasons_message,  # Λεπτομέρειες fuzzy reasoning
            reasons['final_level']  # Αριθμητικός βαθμός 0–100
        )


        self.tests = self.tests[:6] + random.sample(remaining_tests, 8)


    def show_custom_messagebox(self, title, message, reasons_message, final_level_value):
        # Δημιουργία νέου παραθύρου διαλόγου
        dialog = tk.Toplevel(self.root)
        dialog.title(title) # Ορισμός τίτλου
        dialog.configure(bg="#ffffcc")
        width, height = 1200, 850
        self.center_window(dialog, width, height) # Κεντράρισμα παραθύρου


        tk.Label(dialog, text=message, font=("Helvetica", 16), wraplength=450,bg="#ccffff").pack(pady=10)


        tk.Label(dialog, text="Αίτια:", font=("Helvetica", 14, "bold"),bg="#ffffcc").pack(pady=5)
        # Δημιουργία Text widget για αναλυτικά δεδομένα από fuzzy reasoning
        reasons_text = tk.Text(dialog, wrap="word", height=10, width=60, font=("Helvetica", 14), bg="#c4e4ed")
        # Εισαγωγή του μηνύματος που περιγράφει τους fuzzy βαθμούς
        reasons_text.insert("1.0", reasons_message)


        reasons_text.tag_config("bold", font=("Helvetica", 14, "bold"), foreground="blue")


        final_level_text = f"Level τελικός βαθμός: {final_level_value:.2f}"
        start_index = reasons_message.find(final_level_text)
        if start_index != -1:
            #  Υπολογισμός γραμμής και στήλης εντός του Text widget
            line = reasons_message[:start_index].count("\n") + 1
            column = start_index - reasons_message.rfind("\n", 0, start_index) - 1
            start = f"{line}.{column}"
            end = f"{line}.{column + len(final_level_text)}"

            #  Εφαρμογή στυλ "bold" στο αντίστοιχο τμήμα
            reasons_text.tag_add("bold", start, end)

        reasons_text.config(state=tk.DISABLED)
        reasons_text.pack(pady=5)

        style = ttk.Style()
        style.configure(
            "Large.TButton",
            font=("Helvetica", 16),
            padding=(20, 10)
        )


        ttk.Button(dialog, text="OK", command=dialog.destroy, style="Large.TButton").pack(pady=20)

        from PIL import Image, ImageTk
        image = Image.open("3.PNG")
        image = image.resize((400,400))
        photo = ImageTk.PhotoImage(image)

        image_label = tk.Label(dialog, image=photo, bg="#ffffcc")
        image_label.image = photo  # Διατήρηση reference για αποφυγή garbage collection
        image_label.pack(side=tk.LEFT, anchor=tk.SW, padx=10, pady=10)


        dialog.transient(self.root)  # Πάνω από το βασικό παράθυρο
        dialog.grab_set()  # Μπλοκάρει την αλληλεπίδραση με το υπόλοιπο UI
        self.root.wait_window(dialog) # Περιμένει να κλείσει πριν συνεχίσει

    def center_window(self, window, width, height):
        # Υπολογισμός διαστάσεων της οθόνης
        screen_width = window.winfo_screenwidth()
        screen_height = window.winfo_screenheight()

        # Υπολογισμός θέσης για κεντράρισμα
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2

        # Ορισμός θέσης και διαστάσεων
        window.geometry(f"{width}x{height}+{x}+{y}")

    def show_satisfaction_question(self):
        self.clear_screen()

        tk.Label(self.root, text="Πόσο ικανοποιημένος είσαστε από το αποτέλεσμα; (1-10)",
                 font=("Helvetica", 20), bg="#ffffcc").pack(pady=20)

        style = ttk.Style()
        style.configure("Custom.TRadiobutton", font=("Helvetica", 14), padding=10)
        style.configure("Submit.TButton", font=("Helvetica", 14), padding=10)

        satisfaction_frame = tk.Frame(self.root, bg="#ffffcc")
        satisfaction_frame.pack(pady=10)

        for i in range(1, 11):
            radio_button = ttk.Radiobutton(satisfaction_frame, text=str(i),
                                           variable=self.satisfaction, value=str(i),
                                           style="Custom.TRadiobutton")
            radio_button.pack(side=tk.LEFT, padx=10)

        tk.Label(self.root, text="Συστάσεις για βελτίωση:",
                 font=("Helvetica", 16), bg="#ffffcc").pack(pady=10)
        recommendations_entry = tk.Entry(self.root, textvariable=self.recommendations,
                                         width=50, font=("Helvetica", 14))
        recommendations_entry.pack(pady=10)

        ttk.Button(self.root, text="Υποβολή σχολίων", command=self.submit_feedback,
                   style="Submit.TButton").pack(pady=20)

        from PIL import Image, ImageTk
        image = Image.open("2.PNG")
        image = image.resize((400,400))
        photo = ImageTk.PhotoImage(image)

        image_label = tk.Label(self.root, image=photo, bg="#ffffcc")
        image_label.image = photo
        image_label.pack(side=tk.LEFT, anchor=tk.SW, padx=10, pady=10)

    def submit_feedback(self):
        satisfaction_score = self.satisfaction.get()  #  Ανάκτηση βαθμού ικανοποίησης από τα radio buttons
        recommendations = self.recommendations.get() #  Ανάκτηση βαθμού ικανοποίησης από τα radio buttons

        with open("feedback.txt", "a", encoding="utf-8") as file:
            file.write(f"Ονοματεπώνυμο: {self.username.get()}\n")
            file.write(f"Βαθμός Ικανοποίησης: {satisfaction_score}/10\n")
            file.write(f"Συστάσεις: {recommendations}\n")
            file.write(f"Ημερομηνία: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            file.write("=" * 50 + "\n")

        self.show_result() # Μετά την υποβολή, εμφανίζεται η τελική οθόνη σκορ / στατιστικών

    def show_result(self):
        self.clear_screen() #  Καθαρίζουμε την κύρια οθόνη από προηγούμενα widgets (π.χ. ερωτήσεις)

        # Ρύθμιση παραθύρου στα 1200x1200 pixels και κεντράρισμα στην οθόνη του χρήστη
        new_width, new_height = 1200, 1200
        self.root.geometry(f"{new_width}x{new_height}")
        screen_width, screen_height = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        x, y = (screen_width - new_width) // 2, (screen_height - new_height) // 2
        self.root.geometry(f"{new_width}x{new_height}+{x}+{y}")

        # Εμφάνιση συνολικού σκορ (π.χ. "Το αποτέλεσμά σας: 5/14")
        result_label = tk.Label(self.root, text=f"Το αποτέλεσμά σας: {self.score}/{len(self.tests)}",
                                font=("Helvetica", 20), bg="#ffffcc")
        result_label.pack(pady=20)

        # Δημιουργία Text widget για εμφάνιση λεπτομερών απαντήσεων και χρόνου
        result_text = tk.Text(self.root, wrap="word", height=10, width=60, font=("Helvetica", 12))
        result_text.pack(pady=20)

        #  Εμφάνιση κάθε ερώτησης, της απάντησης που έδωσε ο χρήστης και του χρόνου απάντησης
        for answer in self.answers:
            result_text.insert(tk.END, f"Q: {answer['question']}\n") # Εκφώνηση ερώτησης
            result_text.insert(tk.END, f"Η απάντησή σας: {answer['selected_option']}\n") # Απάντηση χρήστη
            result_text.insert(tk.END, f"Χρόνος: {answer['time_taken']:.2f} seconds\n") # Χρόνος απάντησης σε δευτερόλεπτα
            #  Αν η απάντηση είναι λάθος, εμφάνισε και τη σωστή απάντηση με κόκκινο
            if answer["selected_option"] != answer["correct_option"]:
                result_text.insert(tk.END, f"Σωστή απάντηση: {answer['correct_option']}\n", "wrong")
            result_text.insert(tk.END, "\n") # Κενή γραμμή για καλύτερη ανάγνωση

        #  Απενεργοποιούμε την επεξεργασία του Text widget και ορίζουμε το χρώμα λάθους
        result_text.config(state=tk.DISABLED)
        result_text.tag_config("wrong", foreground="red")

        #  Αποθήκευση του αποτελέσματος στο leaderboard.txt (όνομα, σκορ, ημερομηνία)
        filename = "leaderboard.txt"
        with open(filename, mode="a", newline="") as file:
            writer = csv.writer(file)
            writer.writerow([f'"{self.username.get()}"', self.score, datetime.now().strftime('%Y-%m-%d %H:%M:%S')])

        #  Ανάγνωση όλων των βαθμολογιών από το leaderboard
        leaderboard = []
        if os.path.exists(filename):
            with open(filename, "r", newline="") as file:
                reader = csv.reader(file)
                for row in reader:
                    if len(row) == 3:
                        name, score, date = row[0].strip('"'), int(row[1]), row[2]
                        leaderboard.append({"name": name, "score": score, "date": date})

        #  Ταξινόμηση βαθμολογιών από τη μεγαλύτερη προς τη μικρότερη και εμφάνιση μόνο των 10 καλύτερων
        leaderboard = sorted(leaderboard, key=lambda x: x["score"], reverse=True)[:10]

        #  Ταξινόμηση βαθμολογιών από τη μεγαλύτερη προς τη μικρότερη και εμφάνιση μόνο των 10 καλύτερων
        tk.Label(self.root, text="Leaderboard:", font=("Helvetica", 16, "bold"), bg="#ffffcc").pack(pady=10)
        for idx, entry in enumerate(leaderboard, start=1):
            tk.Label(self.root, text=f"{idx}. {entry['name']} - {entry['score']} points ({entry['date']})",
                     font=("Helvetica", 14), bg="#ffffcc").pack(pady=5)

        #  Δημιουργία κάτω frame για εμφάνιση εικόνας και κουμπιών
        bottom_frame = tk.Frame(self.root, bg="#ffffcc")
        bottom_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=10)

        # 🖼 Εμφάνιση διακοσμητικής εικόνας (π.χ. χαρακτήρας , τρόπαιο)
        from PIL import Image, ImageTk
        image = Image.open("4.PNG")
        image = image.resize((400, 400))
        photo = ImageTk.PhotoImage(image)

        image_label = tk.Label(bottom_frame, image=photo, bg="#ffffcc")
        image_label.image = photo # Διατηρούμε την αναφορά για να μην σβηστεί από τη μνήμη
        image_label.pack(side=tk.LEFT, padx=10, pady=10)

        #  Κουμπιά ενεργειών: Επανεκκίνηση εφαρμογής, νέου quiz ή έξοδος
        button_frame = tk.Frame(bottom_frame, bg="#ffffcc")
        button_frame.pack(side=tk.LEFT, padx=20)

        #  Επιστροφή στην αρχική οθόνη (συμπλήρωση ονόματος)
        tk.Button(button_frame, text="Επανεκκίνηση Εφαρμογής",
                  command=lambda: (self.set_root_size(self.default_width, self.default_height),
                                   self.app.create_initial_options_screen()),
                  bg="#cce5ff", fg="black", font=("Helvetica", 14), padx=10, pady=5, width=20).pack(pady=10)

        #  Νέο quiz με τον ίδιο χρήστη
        tk.Button(button_frame, text="Επανεκκίνηση quiz",
                  command=lambda: (self.set_root_size(self.default_width, self.default_height),
                                   self.restart_program()),
                  bg="#ccffcc", fg="black", font=("Helvetica", 14), padx=10, pady=5, width=20).pack(pady=10)

        #  Κλείσιμο εφαρμογής
        #  Επιστροφή στο κεντρικό μενού (quizapp)
        # Κλείσιμο εφαρμογής
        tk.Button(button_frame, text="Έξοδος",command=self.exit_program,bg="#ffcccc", fg="black",
                  font=("Helvetica", 14), padx=10, pady=5, width=20).pack(pady=20)

        self.log_results()     #  Καταγραφή αποτελεσμάτων και στο αρχείο logs

    def reset_quiz_state(self):
        # σταματάει τυχόν παλιό timer
        try:
            if hasattr(self, 'timer_job'):
                self.root.after_cancel(self.timer_job)
        except Exception:
            pass
        try:
            pygame.mixer.stop()
        except Exception:
            pass

        # μηδενισμοί για νέο quiz
        self.score = 0
        self.answers = []
        self.tests = []
        self.current_test = 0
        self.total_time = 0

        # καθαρισμός και των pools που χρησιμοποιηθεί στο determine_user_level
        self.selected_easy_tests = []
        self.selected_medium_tests = []
        self.selected_hard_tests = []

    def restart_program(self):
        if hasattr(self, 'reset_quiz_state'):
            self.reset_quiz_state()
        self.reset_quiz_state()
        self.username.set("")
        self.satisfaction.set("")
        self.recommendations.set("")
        self.set_root_size(self.default_width, self.default_height)
        self.create_welcome_screen()

    def exit_program(self):
        try:
            if hasattr(self, 'timer_job'):
                self.root.after_cancel(self.timer_job)
        except Exception:
            pass
        try:
            pygame.mixer.stop()
        except Exception:
            pass
        self.root.destroy()
        import sys
        sys.exit(0)

    def log_results(self):
        filename = "quiz_results.csv" #  Όνομα αρχείου στο οποίο θα καταγράφονται τα αποτελέσματα
        file_exists = os.path.isfile(filename)  #  Έλεγχος αν το αρχείο υπάρχει ήδη, για να γνωρίζουμε αν χρειάζεται να προσθέσουμε επικεφαλίδες

        with open(filename, mode='a', newline='') as file:
            writer = csv.writer(file)
            if not file_exists:
                writer.writerow(["ΟΝΟΜΑΤΕΠΩΝΥΜΟ", "ΗΜΕΡΟΜΗΝΙΑ", "ΕΡΩΤΗΣΗ", "ΕΠΙΛΟΓΗ", "ΣΩΣΤΗ ΑΠΑΝΤΗΣΗ", "ΧΡΟΝΟΣ", "ΒΑΘΜΟΛΟΓΙΑ",
                                 "ΙΚΑΝΟΠΟΙΗΣΗ", "ΠΡΟΤΑΣΕΙΣ"])

            for answer in self.answers:
                writer.writerow([
                    self.username.get(), # Όνομα χρήστη
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S"), # Timestamp
                    answer["question"], # Εκφώνηση
                    answer["selected_option"], # Τι επέλεξε
                    answer["correct_option"],   # Ποια ήταν η σωστή απάντηση
                    f"{answer['time_taken']:.2f}",  # Χρόνος απάντησης με 2 δεκαδικά
                    self.score, # Συνολικό σκορ του quiz
                    self.satisfaction.get(),  # Βαθμός ικανοποίησης (από radio buttons)
                    self.recommendations.get() # Σχόλια χρήστη (προτάσεις)
                ])

            writer.writerow([])

    def clear_screen(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def on_close(self):
        # καθάρισμα pending timers/ήχων
        try:
            if hasattr(self, 'timer_job'):
                self.root.after_cancel(self.timer_job)
        except Exception:
            pass
        try:
            pygame.mixer.stop()
        except Exception:
            pass

        # επαναφορά του προηγούμενου WM_DELETE_WINDOW handler
        if self.wm_delete:
            self.root.protocol("WM_DELETE_WINDOW", self.wm_delete)
        else:
            # αν δεν υπήρχε, κάν’ το να κλείνει κανονικά την εφαρμογή
            self.root.protocol("WM_DELETE_WINDOW", self.root.destroy)

        # γύρνα στο κεντρικό μενού
        self.clear_screen()
        self.app.create_initial_options_screen()


class GeographyExercises:
    def __init__(self, root, app):
        self.root = root
        self.app = app

    def center_window(self, window, width, height):
        # Υπολογίζει τη θέση ώστε το παράθυρο να εμφανίζεται κεντραρισμένο στην οθόνη
        screen_width = window.winfo_screenwidth()
        screen_height = window.winfo_screenheight()
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        window.geometry(f"{width}x{height}+{x}+{y}")

    def open_solved_exercises_menu(self):
        # Δημιουργεί νέο παράθυρο για τις ασκήσεις γεωγραφίας (χωρίς λύση)
        menu_window = tk.Toplevel(self.root)
        menu_window.title("Ασκήσεις Γεωγραφίας")
        menu_window.configure(bg="#ffffcc")
        self.center_window(menu_window, 1200, 910)

        # Τίτλος ενότητας
        tk.Label(menu_window, text="Επιλέξτε μία από τις ασκήσεις με λύση:",
                 font=("Helvetica", 20), bg="#ffffcc", fg="blue").pack(pady=20)

        # Πλαίσιο που περιέχει όλα τα κουμπιά ασκήσεων
        exercise_frame = tk.Frame(menu_window, bg="#ffffcc")
        exercise_frame.pack(pady=10)

        btn1 = ttk.Button(exercise_frame, text="ΑΣΚΗΣΗ ΑΝΤΙΣΤΟΙΧΙΣΗΣ-1", style="Custom.TButton",
                          command=lambda: self.open_matching_exercise(menu_window))
        btn1.pack(pady=10, fill=tk.X)

        btn2 = ttk.Button(exercise_frame, text="ΆΣΚΗΣΗ ΑΝΤΙΣΤΟΙΧΙΣΗΣ-2", style="Custom.TButton",
                          command=lambda: self.open_matching_exercise_2(menu_window))
        btn2.pack(pady=10, fill=tk.X)

        btn_odd_one = ttk.Button(exercise_frame, text="ΆΣΚΗΣΗ ΔΙΑΓΡΑΦΗΣ", style="Custom.TButton",
                                 command=lambda: self.open_odd_one_out_exercise(menu_window))
        btn_odd_one.pack(pady=10, fill=tk.X)

        btn4 = ttk.Button(exercise_frame, text="ΆΣΚΗΣΗ ΕΥΡΕΣΗΣ ΝΗΣΙΩΝ", style="Custom.TButton",
                          command=lambda: self.open_island_population_exercise(menu_window))
        btn4.pack(pady=10, fill=tk.X)

        btn5 = ttk.Button(exercise_frame, text="ΑΣΚΗΣΗ ΕΥΡΕΣΗΣ ΠΟΛΕΩΝ", style="Custom.TButton",
                          command=lambda: self.open_central_mac_cities_exercise(menu_window))
        btn5.pack(pady=10, fill=tk.X)

        btn6 = ttk.Button(exercise_frame, text="ΆΣΚΗΣΗ ΣΤΑΥΡΟΛΕΞΟΥ-1", style="Custom.TButton",
                          command=lambda: self.open_crossword_exercise(menu_window))
        btn6.pack(pady=10, fill=tk.X)

        btn7 = ttk.Button(exercise_frame, text="ΑΣΚΗΣΗ ΣΤΑΥΡΟΛΕΞΟΥ-2", style="Custom.TButton",
                          command=lambda: self.open_crossword_exercise_2(menu_window))
        btn7.pack(pady=10, fill=tk.X)

        btn_fill_grid = ttk.Button(exercise_frame, text="ΑΣΚΗΣΗ ΣΥΜΠΛΗΡΩΣΗΣ ΚΕΝΩΝ", style="Custom.TButton",
                                   command=lambda: self.open_fill_blanks_grid_exercise(menu_window))
        btn_fill_grid.pack(pady=10, fill=tk.X)

        btn_true_false = ttk.Button(exercise_frame, text="ΑΣΚΗΣΗ ΣΩΣΤΟΥ-ΛΑΘΟΥΣ-1", style="Custom.TButton",
                                    command=lambda: self.open_true_false_exercise(menu_window))
        btn_true_false.pack(pady=10, fill=tk.X)

        btn_true_false = ttk.Button(exercise_frame, text="ΑΣΚΗΣΗ ΣΩΣΤΟΥ-ΛΑΘΟΥΣ-2", style="Custom.TButton",
                                    command=lambda: self.open_true_false_exercise_2(menu_window))
        btn_true_false.pack(pady=10, fill=tk.X)

        def on_close():
            # Αν ο χρήστης κλείσει το παράθυρο, επιστρέφει στην αρχική οθόνη
            menu_window.grab_release()
            menu_window.destroy()
            self.app.create_initial_options_screen()

        ttk.Button(menu_window, text="Κλείσιμο", command=on_close, style="Custom.TButton").pack(pady=20)

        menu_window.transient(self.root)
        menu_window.grab_set()
        menu_window.focus_force()
        menu_window.protocol("WM_DELETE_WINDOW", on_close)

    def open_matching_exercise(self, parent_window):
        # Απόκρυψη και αποδέσμευση του γονικού παραθύρου (μενού)
        parent_window.grab_release()
        parent_window.withdraw()

        # Νέο παράθυρο για την άσκηση αντιστοίχισης
        match_window = tk.Toplevel(self.root)
        match_window.title("Άσκηση Αντιστοίχισης")
        match_window.configure(bg="#ffffcc")
        self.center_window(match_window, 1200, 910)

        correct_answers = [
            "Ποταμός Στρυμόνας",
            "Ιωάννινα",
            "Όρος Μαίναλο",
            "Μυρτώο πέλαγος",
            "Νάξος",
            "Πολύγυρος",
            "Πεδιάδα Θεσσαλίας",
            "Χανιά",
            "Λίμνη Βιστωνίδα",
            "Αμβρακικός κόλπος"
        ]

        # Φόρτωση και προσαρμογή της εικόνας (χάρτη με αριθμούς)
        map_img = Image.open("65.PNG")  # Χάρτης με αριθμούς
        map_img = map_img.resize((600, 800))
        map_photo = ImageTk.PhotoImage(map_img)

        # Προσθήκη εικόνας στο αριστερό μέρος του παραθύρου
        image_label = tk.Label(match_window, image=map_photo, bg="#ffffcc")
        image_label.image = map_photo  # Αποθήκευση της αναφοράς για να μην "καταστραφεί" από garbage collection
        image_label.pack(side=tk.LEFT, padx=20)

        # Πλαίσιο δεξιά για τις απαντήσεις του χρήστη
        answer_frame = tk.Frame(match_window, bg="#ffffcc")
        answer_frame.pack(side=tk.LEFT, padx=20, pady=20)

        # Ετικέτα οδηγιών πάνω από τα πεδία απαντήσεων
        tk.Label(answer_frame, text="Γράψε το σωστό γεωγραφικό όνομα για κάθε αριθμό:",
                 font=("Helvetica", 16), bg="#ffffcc").pack(pady=10)

        # Λίστα για να αποθηκευτούν τα Entry πεδία του χρήστη
        entry_list = []
        for i in range(10):
            # Δημιουργία μίας γραμμής με αριθμό και πεδίο εισαγωγής
            row = tk.Frame(answer_frame, bg="#ffffcc")
            row.pack(pady=5, anchor="w")
            # Εμφάνιση του αριθμού (1 έως 10)
            tk.Label(row, text=f"{i + 1}.", font=("Helvetica", 14), width=3, bg="#ffffcc").pack(side=tk.LEFT)
            # Πεδίο για να εισαγάγει ο χρήστης την απάντηση του
            entry = tk.Entry(row, font=("Helvetica", 14), width=40)
            entry.pack(side=tk.LEFT)
            entry_list.append(entry)

        # Συνάρτηση που αφαιρεί τόνους από τα ελληνικά (π.χ. "Αθήνα" → "Αθηνα")
        def remove_accents(text):
            return ''.join(
                c for c in unicodedata.normalize('NFD', text)
                if unicodedata.category(c) != 'Mn'
            )

        # Συνάρτηση που ελέγχει αν οι απαντήσεις του χρήστη είναι σωστές
        def check_matches():
            incorrect_indices = []  # Λίστα με αριθμούς όπου υπάρχει λάθος

            # Ελέγχει κάθε απάντηση
            for i, entry in enumerate(entry_list):
                user_input = entry.get().strip()  # Τι έγραψε ο χρήστης
                expected = correct_answers[i].strip()  # Η σωστή απάντηση

                # Έλεγχος με κεφαλαία + χωρίς τόνους (πιο αυστηρός)
                if user_input.isupper():
                    if remove_accents(user_input) != remove_accents(expected.upper()):
                        incorrect_indices.append(i + 1)
                else:
                    # Έλεγχος με πεζά (πιο χαλαρός)
                    if user_input.lower() != expected.lower():
                        incorrect_indices.append(i + 1)

            if not incorrect_indices:
                messagebox.showinfo("Μπράβο!", "Όλες οι απαντήσεις είναι σωστές! ✅")
                match_window.grab_release()
                match_window.destroy()
                self.open_solved_exercises_menu()
            else:
                # Εμφάνιση των αριθμών που περιέχουν λάθη
                error_text = "Έχεις λάθος στις παρακάτω θέσεις:\n" + ", ".join(map(str, incorrect_indices))
                messagebox.showwarning("Προσοχή", error_text)

        # Τι γίνεται αν ο χρήστης κλείσει το παράθυρο
        def on_close():
            match_window.grab_release()
            match_window.destroy()
            self.open_solved_exercises_menu()  # Επιστροφή στο μενού

        # Κουμπί ελέγχου απαντήσεων
        ttk.Button(answer_frame, text="Έλεγχος Απαντήσεων", style="Custom.TButton", command=check_matches).pack(
            pady=20)

        # Ρυθμίσεις για το κλείσιμο παραθύρου και αποκλειστική χρήση
        match_window.protocol("WM_DELETE_WINDOW", on_close)
        match_window.transient(self.root)
        match_window.grab_set()
        match_window.focus_force()

    def open_matching_exercise_2(self, parent_window):
        # Απόκρυψη και αποδέσμευση του παραθύρου μενού
        parent_window.grab_release()
        parent_window.withdraw()

        # Δημιουργία παραθύρου για την Άσκηση Αντιστοίχισης 2
        match_window = tk.Toplevel(self.root)
        match_window.title("Άσκηση Αντιστοίχισης 2")
        match_window.configure(bg="#ffffcc")
        self.center_window(match_window, 1200, 910)

        # Τίτλος και οδηγίες για τον χρήστη
        tk.Label(match_window, text="Αντιστοίχισε κάθε γεωγραφικό όνομα με την κατηγορία του:",
                 font=("Helvetica", 18), bg="#ffffcc", fg="blue").pack(pady=20)

        # Λίστα γεωγραφικών ονομάτων και η σωστή κατηγορία τους
        items = [
            ("1. Όλυμπος", "Βουνό"),
            ("2. Νέστος", "Ποταμός"),
            ("3. Πάρνωνας", "Βουνό"),
            ("4. Οίτη", "Βουνό"),
            ("5. Άραχθος", "Ποταμός"),
            ("6. Έβρος", "Ποταμός"),
            ("7. Βόλβη", "Λίμνη"),
            ("8. Πηνειός", "Ποταμός"),
            ("9. Παμβώτιδα", "Λίμνη"),
            ("10. Ορεστιάδα", "Λίμνη"),
            ("11. Λυσιμαχία", "Λίμνη"),
            ("12. Δίκτη", "Βουνό"),
        ]

        categories = ["Βουνό", "Ποταμός", "Λίμνη"]
        entry_refs = []  # Λίστα που θα κρατήσει τις μεταβλητές (StringVar) και τις σωστές απαντήσεις

        container = tk.Frame(match_window, bg="#ffffcc")
        container.pack()

        for name, correct in items:
            row = tk.Frame(container, bg="#ffffcc")
            row.pack(pady=5, anchor="w")
            # Ετικέτα με το όνομα
            tk.Label(row, text=name, font=("Helvetica", 14), width=15, anchor="w", bg="#ffffcc").pack(side=tk.LEFT)

            # Drop-down με τις διαθέσιμες κατηγορίες
            var = tk.StringVar()
            box = ttk.Combobox(row, textvariable=var, values=categories, font=("Helvetica", 14),
                               state="readonly", width=15)
            box.pack(side=tk.LEFT, padx=10)

            # Φύλαξη του ζευγαριού (επιλογή χρήστη, σωστή κατηγορία)
            entry_refs.append((var, correct))

        def remove_accents(text):
            return ''.join(
                c for c in unicodedata.normalize('NFD', text)
                if unicodedata.category(c) != 'Mn'
            )

        def check_match_2():

            incorrect_indices = []  # Αριθμοί με λάθος κατηγοριοποίηση

            for i, (var, correct) in enumerate(entry_refs):
                user_input = var.get().strip()  # Επιλογή του χρήστη
                # Έλεγχος με ή χωρίς κεφαλαία / τόνους
                if user_input.isupper():
                    if remove_accents(user_input) != remove_accents(correct.upper()):
                        incorrect_indices.append(str(i + 1))
                else:
                    if user_input.lower() != correct.lower():
                        incorrect_indices.append(str(i + 1))

            if not incorrect_indices:
                # Όλες οι απαντήσεις σωστές
                messagebox.showinfo("Μπράβο!", "Όλες οι απαντήσεις είναι σωστές! ✅")
                match_window.grab_release()
                match_window.destroy()
                self.open_solved_exercises_menu()
            else:
                # Εμφάνιση των αριθμών που είναι λάθος
                messagebox.showwarning(
                    "Λάθος",
                    "Υπάρχουν λάθη στις ερωτήσεις: " + ", ".join(incorrect_indices) + ". Δοκίμασε ξανά."
                )

        def on_close():
            match_window.grab_release()
            match_window.destroy()
            self.open_solved_exercises_menu()

        ttk.Button(match_window,
                   text="Έλεγχος Απαντήσεων",
                   style="Custom.TButton",
                   command=check_match_2).pack(pady=20)

        match_window.protocol("WM_DELETE_WINDOW", on_close)
        match_window.transient(self.root)
        match_window.grab_set()
        match_window.focus_force()

    def open_odd_one_out_exercise(self, parent_window):
        # Απόκρυψη και αποδέσμευση του παραθύρου μενού ασκήσεων
        parent_window.grab_release()
        parent_window.withdraw()

        # Δημιουργία νέου παραθύρου για την άσκηση "παράταιρο"
        window = tk.Toplevel(self.root)
        window.title("Άσκηση: Ποια λέξη δεν ταιριάζει;")
        window.configure(bg="#ffffcc")
        self.center_window(window, 1200, 910)  # Κεντράρισμα παραθύρου

        # Ετικέτα οδηγιών στην κορυφή
        tk.Label(window, text="Διάλεξε τη λέξη που ΔΕΝ ταιριάζει σε κάθε γραμμή:",
                 font=("Helvetica", 18), bg="#ffffcc", fg="blue").pack(pady=20)

        # Λίστα ερωτήσεων (τετράδες επιλογών) και η σωστή απάντηση για κάθε μία
        sets = [
            (["Χολαργός", "Περιστέρι", "Πολίχνη", "Κηφισιά"], "Πολίχνη"),
            (["Αμπελόκηποι", "Μενεμένη", "Νεάπολη", "Πάργα"], "Πάργα"),
            (["Πήλιο", "Αώος", "Μαίναλο", "Παρνασσός"], "Αώος"),
            (["Στυμφαλία", "Ορεστιάδα", "Βεγορίτιδα", "Βόλβη"], "Στυμφαλία"),
            (["Ρόδος", "Σκόπελος", "Σκιάθος", "Αλόννησος"], "Ρόδος"),
            (["Πάτρα", "Πύργος", "Κόρινθος", "Άμφισσα"], "Άμφισσα"),
            (["Στερεά Ελλάδα", "Ήπειρος", "Κέρκυρα", "Θεσσαλία"], "Κέρκυρα"),
            (["Βόλος", "Θεσσαλονίκη", "Καρδίτσα", "Χανιά"], "Καρδίτσα"),
            (["Αστυπάλαια", "Μεσολόγγι", "Νίσυρος", "Σαμοθράκη"], "Μεσολόγγι"),
            (["Αττικής", "Σπάρτης", "Αχαΐας", "Ροδόπης"], "Σπάρτης"),
        ]

        answer_vars = []  # Λίστα μεταβλητών που αποθηκεύουν τις επιλογές του χρήστη
        # Δημιουργία οριζόντιων γραμμών για κάθε ερώτηση
        for i, (options, correct) in enumerate(sets):
            row_frame = tk.Frame(window, bg="#ffffcc")
            row_frame.pack(anchor="w", padx=20, pady=5)
            # Αρίθμηση ερώτησης
            tk.Label(row_frame, text=f"{i + 1}.", font=("Helvetica", 14), bg="#ffffcc").pack(side=tk.LEFT, padx=10)

            var = tk.StringVar()  # Μεταβλητή για την επιλογή του χρήστη
            answer_vars.append((var, correct))  # Συνδέουμε την επιλογή με τη σωστή απάντηση

            # Δημιουργία ενός radio button για κάθε πιθανή επιλογή
            for option in options:
                ttk.Radiobutton(row_frame, text=option, variable=var, value=option).pack(side=tk.LEFT, padx=10)

        # Συνάρτηση ελέγχου απαντήσεων
        def check_odd_ones():
            incorrect_indices = []  # Θέσεις με λάθος απαντήσεις

            for i, (var, correct) in enumerate(answer_vars):
                if var.get() != correct:
                    incorrect_indices.append(str(i + 1))  # Καταγραφή αριθμού ερώτησης

            # Αν όλες σωστές
            if not incorrect_indices:
                messagebox.showinfo("Μπράβο!", "Όλες οι απαντήσεις είναι σωστές! ✅")
                window.grab_release()
                window.destroy()
                self.open_solved_exercises_menu()
            else:
                # Μήνυμα με τους αριθμούς των ερωτήσεων που έχουν λάθος
                messagebox.showwarning(
                    "Λάθος",
                    "Υπάρχουν λάθη στις ερωτήσεις: " + ", ".join(incorrect_indices) + ".\nΔοκίμασε ξανά."
                )

        # Κουμπί που καλεί τον έλεγχο απαντήσεων
        ttk.Button(window, text="Έλεγχος Απαντήσεων", style="Custom.TButton", command=check_odd_ones).pack(pady=20)

        # Τι γίνεται όταν ο χρήστης κλείσει το παράθυρο
        def on_close():
            window.grab_release()
            window.destroy()
            self.open_solved_exercises_menu()

        # Ρυθμίσεις παραθύρου για αποκλειστική λειτουργία
        window.protocol("WM_DELETE_WINDOW", on_close)
        window.transient(self.root)
        window.grab_set()
        window.focus_force()

    def open_island_population_exercise(self, parent_window):
        # Απόκρυψη του παραθύρου μενού ασκήσεων
        parent_window.grab_release()
        parent_window.withdraw()

        # Δημιουργία νέου παραθύρου για την άσκηση
        window = tk.Toplevel(self.root)
        window.title("Άσκηση: Νησιά με πληθυσμό > 10.000")
        window.configure(bg="#ffffcc")
        self.center_window(window, 1200, 910)

        zoom_label = tk.Label(window, text="Συμπλήρωσε 5 ελληνικά νησιά με πληθυσμό πάνω από 10.000 κατοίκους:",
                              font=("Helvetica", 18), bg="#ffffcc", fg="blue")
        zoom_label.pack(pady=20)

        correct_islands = {"Κρήτη", "Εύβοια", "Ρόδος", "Λέσβος", "Κέρκυρα"}

        entry_frame = tk.Frame(window, bg="#ffffcc")
        entry_frame.pack(pady=10)

        entries = []
        for i in range(5):
            # Δημιουργία 5 πεδίων εισόδου για 5 απαντήσεις
            row = tk.Frame(entry_frame, bg="#ffffcc")
            row.pack(pady=5)
            tk.Label(row, text=f"{i + 1}.", font=("Helvetica", 14), bg="#ffffcc").pack(side=tk.LEFT, padx=5)
            entry = tk.Entry(row, font=("Helvetica", 14), width=30)
            entry.pack(side=tk.LEFT)
            entries.append(entry)

        def remove_accents(text):
            return ''.join(
                c for c in unicodedata.normalize('NFD', text)
                if unicodedata.category(c) != 'Mn'
            )

        def check_islands():
            # Μετατροπή σωστών απαντήσεων σε πεζά χωρίς τόνους
            expected = [remove_accents(c.lower()) for c in correct_islands]

            user_inputs = [e.get().strip() for e in entries]  # Απαντήσεις χρήστη
            matched = set()
            wrong_indices = []

            for idx, val in enumerate(user_inputs):
                # Καθαρισμός εισόδου: πάντα πεζά και χωρίς τόνους
                val_clean = remove_accents(val.lower())
                if val_clean in expected and val_clean not in matched:
                    matched.add(val_clean)
                else:
                    wrong_indices.append(idx + 1)

            if len(matched) == 5 and not wrong_indices:
                messagebox.showinfo("Μπράβο!", "Όλες οι απαντήσεις είναι σωστές! ✅")
                window.grab_release()
                window.destroy()
                self.open_solved_exercises_menu()
            else:
                msg = "Έχεις κάνει λάθος στα πεδία με αριθμούς:\n"
                msg += ", ".join(str(i) for i in wrong_indices)
                messagebox.showwarning("Λάθος", msg)
                if wrong_indices:
                    entries[wrong_indices[0] - 1].focus_set()

        ttk.Button(window, text="Έλεγχος Απαντήσεων", style="Custom.TButton", command=check_islands).pack(pady=20)

        def on_close():
            window.grab_release()
            window.destroy()
            self.open_solved_exercises_menu()

        window.protocol("WM_DELETE_WINDOW", on_close)
        window.transient(self.root)
        window.grab_set()
        window.focus_force()

    def open_central_mac_cities_exercise(self, menu_window):
        # Δημιουργία νέου παραθύρου για την άσκηση
        window = tk.Toplevel(self.root)
        window.title("Άσκηση: Πόλεις Κεντρικής Μακεδονίας")
        window.configure(bg="#ffffcc")
        self.center_window(window, 1200, 910)  # Κεντράρισμα στο κέντρο της οθόνης

        correct_cities = {"Θεσσαλονίκη", "Σέρρες", "Κατερίνη", "Βέροια", "Κιλκίς"}
        self.city_entries = []  # Αποθήκευση των πεδίων εισαγωγής για χρήση παρακάτω

        tk.Label(window, text="Γράψε 5 πόλεις της Περιφέρειας Κεντρικής Μακεδονίας:",
                 font=("Helvetica", 18), bg="#ffffcc", fg="blue").pack(pady=20)

        entry_frame = tk.Frame(window, bg="#ffffcc")
        entry_frame.pack()

        for i in range(5):
            # Δημιουργία μίας σειράς: Αριθμός + Πεδίο εισαγωγής
            row = tk.Frame(entry_frame, bg="#ffffcc")
            row.pack(pady=5)
            tk.Label(row, text=f"{i + 1}.", font=("Helvetica", 14), bg="#ffffcc").pack(side=tk.LEFT, padx=5)
            entry = tk.Entry(row, font=("Helvetica", 14), width=30)
            entry.pack(side=tk.LEFT)
            self.city_entries.append(entry)

        def remove_accents(text):
            return ''.join(
                c for c in unicodedata.normalize('NFD', text)
                if unicodedata.category(c) != 'Mn'
            )

        def check_cities():
            # Δημιουργία "καθαρών" αναφορών (πεζά, χωρίς τόνους)
            expected = [remove_accents(city.lower()) for city in correct_cities]
            inputs = [e.get().strip() for e in self.city_entries]  # Ανάγνωση απαντήσεων χρήστη
            matched = set()  # Αποθήκευση των σωστών απαντήσεων
            wrong_indices = []  # Θέσεις με λάθη ή επαναλήψεις

            for idx, val in enumerate(inputs):
                # Καθαρισμός εισόδου: πάντα πεζά και χωρίς τόνους
                val_clean = remove_accents(val.lower())
                if val_clean in expected and val_clean not in matched:
                    matched.add(val_clean)
                else:
                    wrong_indices.append(idx + 1)

            if len(matched) == 5 and not wrong_indices:
                # Επιτυχής απάντηση
                messagebox.showinfo("Σωστά!", "Μπράβο! Όλες οι απαντήσεις είναι σωστές ✅")
                window.grab_release()
                window.destroy()
                self.open_solved_exercises_menu()
            else:
                # Ενημέρωση για λάθος πεδία
                msg = "Έχεις κάνει λάθος στα πεδία με αριθμούς:\n" + ", ".join(str(i) for i in wrong_indices)
                messagebox.showwarning("Λάθος", msg)

                # Τοποθέτηση δρομέα στο πρώτο λάθος πεδίο
                if wrong_indices:
                    self.city_entries[wrong_indices[0] - 1].focus_set()

        ttk.Button(window, text="Έλεγχος Απαντήσεων", style="Custom.TButton", command=check_cities).pack(pady=20)

        def on_close():
            window.grab_release()
            window.destroy()
            self.open_solved_exercises_menu()

        window.protocol("WM_DELETE_WINDOW", on_close)

        menu_window.grab_release()
        menu_window.destroy()

        window.transient(self.root)
        window.grab_set()
        window.focus_force()

    def open_crossword_exercise(self, parent_window):
        # Εισαγωγή των απαιτούμενων modules
        import tkinter as tk
        from tkinter import messagebox

        # Απόκρυψη του προηγούμενου παραθύρου
        parent_window.grab_release()
        parent_window.withdraw()

        # Δημιουργία νέου παραθύρου για το σταυρόλεξο
        window = tk.Toplevel(self.root)
        window.title("Σταυρόλεξο: Γεωγραφία Ελλάδας")
        window.configure(bg="#ffffcc")
        self.center_window(window, 1200, 910)

        grid_frame = tk.Frame(window, bg="#ffffcc")
        grid_frame.pack(pady=20)

        rows, cols = 13, 16
        crossword_entries = {}  # Θα κρατήσει όλα τα ενεργά (συμπληρώσιμα) κελιά
        # Θέσεις με γράμματα (σωστές απαντήσεις)
        correct_answers = {
            # ΟΡΙΖΟΝΤΙΑ
            (10, 9): "Π", (10, 10): "Α", (10, 11): "Τ", (10, 12): "Ρ", (10, 13): "Α",
            (9, 1): "Μ", (9, 2): "Α", (9, 3): "Ρ", (9, 4): "Μ", (9, 5): "Α", (9, 6): "Ρ", (9, 7): "Ι",
            (6, 4): "Κ", (6, 5): "Υ", (6, 6): "Κ", (6, 7): "Λ", (6, 8): "Α", (6, 9): "Δ", (6, 10): "Ε",
            (6, 11): "Σ",
            (8, 10): "Κ", (8, 11): "Ν", (8, 12): "Ω", (8, 13): "Σ", (8, 14): "Ο", (8, 15): "Σ",
            (3, 1): "Η", (3, 2): "Π", (3, 3): "Ε", (3, 4): "Ι", (3, 5): "Ρ", (3, 6): "Ο", (3, 7): "Σ",
            # ΚΑΘΕΤΑ
            (3, 5): "Ρ", (4, 5): "Ι", (5, 5): "Ο", (6, 5): "Υ",
            (1, 7): "Θ", (2, 7): "Ε", (3, 7): "Σ", (4, 7): "Σ", (5, 7): "Α", (6, 7): "Λ", (7, 7): "Ο", (8, 7): "Ν",
            (9, 7): "Ι", (10, 7): "Κ", (11, 7): "Η",
            (6, 10): "Ε", (7, 10): "Υ", (8, 10): "Κ", (9, 10): "Ρ", (10, 10): "Α", (11, 10): "Τ", (12, 10): "Ο",
        }

        # Θέσεις όπου εμφανίζονται αριθμοί ερωτήσεων
        numbers = {
            (10, 8): "1",
            (2, 5): "2",
            (0, 7): "3",
            (5, 10): "4",
            (3, 0): "5",
            (9, 0): "6",
            (6, 3): "7",
            (8, 9): "8",
        }

        # Δημιουργία του πλέγματος
        for r in range(rows):
            for c in range(cols):
                # Κάθε κελί είναι Frame 40x40 με περίγραμμα
                cell = tk.Frame(grid_frame, width=40, height=40, bg="#ffffff", highlightbackground="black",
                                highlightthickness=1)
                cell.grid_propagate(False)
                cell.grid(row=r, column=c)

                # Αν η θέση έχει απάντηση → ενεργό κελί
                if (r, c) in correct_answers:
                    # Επιτρέπει 1 μόνο γράμμα και μόνο αλφαβητικό χαρακτήρα
                    vcmd = (window.register(lambda s: len(s) <= 1 and (s == "" or s.isalpha())), "%P")
                    entry = tk.Entry(cell, width=2, justify="center", font=("Helvetica", 14), validate="key",
                                     validatecommand=vcmd)
                    entry.pack(expand=True)
                    crossword_entries[(r, c)] = entry
                else:
                    # Αν δεν είναι μέρος λέξης → γκρι φόντο
                    cell.configure(bg="#999999")

        # Τοποθέτηση αριθμών εκφώνησης στα αντίστοιχα σημεία
        for (r, c), num in numbers.items():
            label = tk.Label(grid_frame, text=num, bg="#ffffff", fg="blue", font=("Helvetica", 10, "bold"))
            label.place(in_=grid_frame, x=c * 40 + 2, y=r * 40 + 2)

        # Εμφάνιση εκφωνήσεων
        definitions_frame = tk.Frame(window, bg="#ffffcc")
        definitions_frame.pack(pady=10)

        # Εκφωνήσεις Οριζόντιες
        tk.Label(definitions_frame, text="ΟΡΙΖΟΝΤΙΑ:", font=("Helvetica", 14, "bold"), bg="#ffffcc").pack(
            anchor="w")
        horiz = [
            "1. Πρωτεύουσα του νομού Αχαΐας.",
            "5. Η Άρτα ανήκει σε αυτή την περιφερειακή ενότητα.",
            "6. Χωριό της Εύβοιας κοντά στην Κάρυστο.",
            "7. Η Πάρος ανήκει σε αυτό το νησιωτικό σύμπλεγμα.",
            "8. Αρχαία πόλη του νομού Ηρακλείου."
        ]
        for q in horiz:
            tk.Label(definitions_frame, text=q, font=("Helvetica", 12), bg="#ffffcc").pack(anchor="w")

        # Εκφωνήσεις Κάθετες
        tk.Label(definitions_frame, text="ΚΑΘΕΤΑ:", font=("Helvetica", 14, "bold"), bg="#ffffcc").pack(anchor="w",
                                                                                                       pady=(10, 0))
        vert = [
            "2. Γνωστή γέφυρα.",
            "3. Η δεύτερη σε πληθυσμό πόλη της Ελλάδας.",
            "4. Είναι το κλίμα της Ελλάδας."
        ]
        for q in vert:
            tk.Label(definitions_frame, text=q, font=("Helvetica", 12), bg="#ffffcc").pack(anchor="w")

        # Συνάρτηση ελέγχου του σταυρόλεξου
        def check_crossword():
            # Συντεταγμένες γραμμάτων για κάθε λέξη
            horizontal_words = {
                1: [(10, 9), (10, 10), (10, 11), (10, 12), (10, 13)],
                6: [(9, 1), (9, 2), (9, 3), (9, 4), (9, 5), (9, 6), (9, 7)],
                7: [(6, 4), (6, 5), (6, 6), (6, 7), (6, 8), (6, 9), (6, 10), (6, 11)],
                8: [(8, 10), (8, 11), (8, 12), (8, 13), (8, 14), (8, 15)],
                5: [(3, 1), (3, 2), (3, 3), (3, 4), (3, 5), (3, 6), (3, 7)],
            }

            vertical_words = {
                2: [(3, 5), (4, 5), (5, 5), (6, 5)],
                3: [(1, 7), (2, 7), (3, 7), (4, 7), (5, 7), (6, 7), (7, 7), (8, 7), (9, 7), (10, 7), (11, 7)],
                4: [(6, 10), (7, 10), (8, 10), (9, 10), (10, 10), (11, 10)],
            }

            # Βοηθητική συνάρτηση για έλεγχο μιας λέξης
            def check_word(letter_positions, correct_map):
                is_correct = True
                for pos in letter_positions:
                    entry = crossword_entries.get(pos)
                    if not entry:
                        continue
                    user_char = entry.get().strip().upper()
                    if user_char != correct_map[pos]:
                        entry.config(fg="red")  # Αν είναι λάθος, γίνεται κόκκινο
                        is_correct = False
                    else:
                        entry.config(fg="black")  # Αν είναι σωστό, επαναφορά σε μαύρο
                return is_correct

            incorrect = []

            # Έλεγχος όλων των οριζόντιων λέξεων
            for num, positions in horizontal_words.items():
                if not check_word(positions, correct_answers):
                    incorrect.append(f"Οριζόντια {num}")

            # Έλεγχος όλων των κάθετων λέξεων
            for num, positions in vertical_words.items():
                if not check_word(positions, correct_answers):
                    incorrect.append(f"Κάθετα {num}")

            # Εμφάνιση μηνύματος ανάλογα με τα αποτελέσματα
            if incorrect:
                msg = "Λάθος στις λέξεις: " + ", ".join(incorrect)
                messagebox.showwarning("Λάθος", msg)
            else:
                messagebox.showinfo("Σωστά!", "Όλες οι απαντήσεις είναι σωστές!")
                window.grab_release()
                window.destroy()
                self.open_solved_exercises_menu()

        ttk.Button(window, text="Έλεγχος", command=check_crossword).pack(pady=20)

        def on_close():
            window.grab_release()
            window.destroy()
            self.open_solved_exercises_menu()

        window.protocol("WM_DELETE_WINDOW", on_close)
        window.transient(self.root)
        window.grab_set()
        window.focus_force()

    def open_crossword_exercise_2(self, parent_window):
        # Εισαγωγή των απαραίτητων modules (αν δεν έχουν ήδη γίνει)
        import tkinter as tk
        from tkinter import messagebox

        # Απόκρυψη και αποδέσμευση γονικού παραθύρου (μενού)
        parent_window.grab_release()
        parent_window.withdraw()

        # Δημιουργία παραθύρου άσκησης
        window = tk.Toplevel(self.root)
        window.title("Σταυρόλεξο: Γεωγραφία Ελλάδας")
        window.configure(bg="#ffffcc")
        self.center_window(window, 1200, 960)

        grid_frame = tk.Frame(window, bg="#ffffcc")
        grid_frame.pack(pady=20)

        rows, cols = 13, 16  # Μέγεθος πλέγματος
        crossword_entries = {}  # Λεξικό για τα ενεργά κελιά του σταυρόλεξου
        correct_answers = {
            # ΟΡΙΖΟΝΤΙΑ
            (5, 5): "Α", (5, 6): "Ρ", (5, 7): "Γ", (5, 8): "Ο", (5, 9): "Σ", (5, 10): "Τ", (5, 11): "Ο",(5, 12): "Λ", (5, 13): "Ι",
            (2, 4): "Μ", (2, 5): "Α", (2, 6): "Λ", (2, 7): "Ε", (2, 8): "Α", (2, 9): "Σ",
            (7, 1): "Κ", (7, 2): "Α", (7, 3): "Λ", (7, 4): "Α", (7, 5): "Μ", (7, 6): "Α", (7, 7): "Τ", (7, 8): "Α",
            (3, 8): "Ι", (3, 9): "Κ", (3, 10): "Α", (3, 11): "Ρ", (3, 12): "Ι", (3, 13): "Α",
            (10, 4): "Κ", (10, 5): "Α", (10, 6): "Σ", (10, 7): "Τ", (10, 8): "Ο", (10, 9): "Ρ", (10, 10): "Ι", (10, 11): "Α",
            # ΚΑΘΕΤΑ
            (3, 3): "Κ", (4, 3): "Ε", (5, 3): "Α",
            (2, 5): "Α", (3, 5): "Λ", (4, 5): "Ι", (5, 5): "Α", (6, 5): "Κ", (7, 5): "Μ", (8, 5): "Ο", (9, 5): "Ν",(10, 5): "Α", (11, 5): "Σ",
            (7, 6): "Α", (8, 6): "Ω", (9, 6): "Ο", (10, 6): "Σ",
            (1, 8): "Π", (2, 8): "Α", (3, 8): "Ι", (4, 8): "Κ", (5, 8): "Ο",
            (2, 13): "Λ", (3, 13): "Α", (4, 13): "Ρ", (5, 13): "Ι", (6, 13): "Σ", (7, 13): "Α",
        }

        # Θέσεις όπου εμφανίζονται αριθμοί εκφώνησης
        numbers = {
            (5, 4): "1",
            (1, 5): "3",
            (2, 3): "4",
            (0, 8): "5",
            (1, 13): "6",
            (7, 0): "7",
            (3, 7): "8",
            (10, 3): "9",
            (6, 6): "10",
        }

        # Δημιουργία κελιών πλέγματος
        for r in range(rows):
            for c in range(cols):
                cell = tk.Frame(grid_frame, width=40, height=40, bg="#ffffff", highlightbackground="black",
                                highlightthickness=1)
                cell.grid_propagate(False)
                cell.grid(row=r, column=c)

                # Αν το κελί είναι ενεργό (συμπληρώσιμο)
                if (r, c) in correct_answers:
                    vcmd = (window.register(lambda s: len(s) <= 1 and (s == "" or s.isalpha())), "%P")
                    entry = tk.Entry(cell, width=2, justify="center", font=("Helvetica", 14), validate="key",
                                     validatecommand=vcmd)
                    entry.pack(expand=True)
                    crossword_entries[(r, c)] = entry
                else:
                    # Αν το κελί είναι ανενεργό (γκρι)
                    cell.configure(bg="#999999")

        # Τοποθέτηση αριθμών στα κελιά των εκφωνήσεων
        for (r, c), num in numbers.items():
            label = tk.Label(grid_frame, text=num, bg="#ffffff", fg="blue", font=("Helvetica", 10, "bold"))
            label.place(in_=grid_frame, x=c * 40 + 2, y=r * 40 + 2)

        # Εμφάνιση εκφωνήσεων
        definitions_frame = tk.Frame(window, bg="#ffffcc")
        definitions_frame.pack(pady=10)

        # Εκφωνήσεις οριζοντίως
        tk.Label(definitions_frame, text="ΟΡΙΖΟΝΤΙΑ:", font=("Helvetica", 14, "bold"), bg="#ffffcc").pack(
            anchor="w")
        horiz = [
            "1. Πρωτεύουσα νησιού του Ιονίου πελάγους.",
            "4. Ακρωτήριο στο νότιο μέρος της Πελοποννήσου.",
            "7. Πρωτεύουσα του νομού Μεσσηνίας.",
            "8. Νησί δυτικά της Σάμου στο οποίο βρίσκεται ο Εύδηλος.",
            "9. Στην πόλη αυτή βρίσκεται η λίμνη Ορεστιάδα."
        ]
        for q in horiz:
            tk.Label(definitions_frame, text=q, font=("Helvetica", 12), bg="#ffffcc").pack(anchor="w")

        tk.Label(definitions_frame, text="ΚΑΘΕΤΑ:", font=("Helvetica", 14, "bold"), bg="#ffffcc").pack(anchor="w",
                                                                                                       pady=(10, 0))
        # Εκφωνήσεις καθέτως
        vert = [
            "3. Το μεγαλύτερο ποτάμι της χώρας μας.",
            "4. Νησί των Κυκλάδων κοντά στο Σούνιο.",
            "5. Όρος στην περιοχή Πέλλας και Κιλκίς.",
            "6. Η μεγαλύτερη σε πληθυσμό πόλη της Θεσσαλίας.",
            "10. Ποταμός της Ηπείρου που εισέρχεται στην Αλβανία."
        ]
        for q in vert:
            tk.Label(definitions_frame, text=q, font=("Helvetica", 12), bg="#ffffcc").pack(anchor="w")

        # Συνάρτηση ελέγχου του σταυρόλεξου
        def check_crossword():
            # Θέσεις γραμμάτων για κάθε οριζόντια λέξη
            horiz_words = {
                1: [(5, 5), (5, 6), (5, 7), (5, 8), (5, 9), (5, 10), (5, 11), (5, 12)],
                4: [(2, 4), (2, 5), (2, 6), (2, 7), (2, 8), (2, 9)],
                7: [(7, 1), (7, 2), (7, 3), (7, 4), (7, 5), (7, 6), (7, 7), (7, 8)],
                8: [(3, 8), (3, 9), (3, 10), (3, 11), (3, 12), (3, 13)],
                9: [(10, 4), (10, 5), (10, 6), (10, 7), (10, 8), (10, 9), (10, 10), (10, 11)],
            }

            # Θέσεις γραμμάτων για κάθε κάθετη λέξη
            vert_words = {
                4: [(3, 3), (4, 3), (5, 3)],
                3: [(2, 5), (3, 5), (4, 5), (5, 5), (6, 5), (7, 5), (8, 5), (9, 5), (10, 5), (11, 5)],
                5: [(1, 8), (2, 8), (3, 8), (4, 8),(5, 8)],
                6: [(2, 13), (3, 13), (4, 13), (5, 13), (6, 13), (7, 13)],
                10: [(6, 6), (7, 6), (8, 6), (9, 6)],
            }
            incorrect = []  # ✅ πρέπει να το δηλώσεις ΠΡΙΝ το χρησιμοποιήσεις

            def check_word(letter_positions, correct_map):
                is_correct = True
                for pos in letter_positions:
                    entry = crossword_entries.get(pos)
                    if not entry:
                        continue
                    user_char = entry.get().strip().upper()
                    if user_char != correct_map[pos]:
                        entry.config(fg="red")  # Αν είναι λάθος, γίνεται κόκκινο
                        is_correct = False
                    else:
                        entry.config(fg="black")  # Αν είναι σωστό, επαναφορά σε μαύρο
                return is_correct

            incorrect = []

            # Έλεγχος όλων των οριζόντιων λέξεων
            for num, positions in horiz_words.items():
                if not check_word(positions, correct_answers):
                    incorrect.append(f"Οριζόντια {num}")

            # Έλεγχος όλων των κάθετων λέξεων
            for num, positions in vert_words.items():
                if not check_word(positions, correct_answers):
                    incorrect.append(f"Κάθετα {num}")

            # Εμφάνιση μηνύματος
            if incorrect:
                msg = "Λάθος στις λέξεις: " + ", ".join(incorrect)
                messagebox.showwarning("Λάθος", msg)
            else:
                messagebox.showinfo("Σωστά!", "Όλες οι απαντήσεις είναι σωστές!")
                window.grab_release()
                window.destroy()
                self.open_solved_exercises_menu()

        # Κουμπί ελέγχου
        ttk.Button(window, text="Έλεγχος", command=check_crossword).pack(pady=20)

        # Διαχείριση κλεισίματος παραθύρου
        def on_close():
            window.grab_release()
            window.destroy()
            self.open_solved_exercises_menu()

        window.protocol("WM_DELETE_WINDOW", on_close)
        window.transient(self.root)
        window.grab_set()
        window.focus_force()

    def open_fill_blanks_grid_exercise(self, parent_window):

        # Απόκρυψη του παραθύρου μενού
        parent_window.grab_release()
        parent_window.withdraw()

        # Δημιουργία νέου παραθύρου για την άσκηση
        window = tk.Toplevel(self.root)
        window.title("Σταυρόλεξο: Γεωγραφία Ελλάδας")
        window.configure(bg="#ffffcc")
        self.center_window(window, 1200, 910)

        # Πλαίσιο για το πλέγμα του σταυρόλεξου
        grid_frame = tk.Frame(window, bg="#ffffcc")
        grid_frame.pack(pady=20)

        rows, cols = 13, 16  # Διαστάσεις του πλέγματος
        crossword_entries = {}  # Λεξικό για τα editable κελιά

        # Λεξικό με τις σωστές απαντήσεις. Τα κελιά με "" είναι προγεμισμένα
        correct_answers = {
            # ΟΡΙΖΟΝΤΙΑ
            (0, 4): "Ο", (0, 5): "", (0, 6): "Ρ", (0, 7): "Υ", (0, 8): "Σ",
            (1, 2): "Α", (1, 3): "Λ", (1, 4): "Φ", (1, 5): "", (1, 6): "Ι", (1, 7): "Ο", (1, 8): "Σ",
            (2, 4): "Ο", (2, 5): "", (2, 6): "Σ", (2, 7): "Α",
            (3, 3): "Θ", (3, 4): "Α", (3, 5): "", (3, 6): "Ο", (3, 7): "Σ",
            (4, 1): "Α", (4, 2): "Μ", (4, 3): "Β", (4, 4): "Ρ", (4, 5): "", (4, 6): "Κ", (4, 7): "Ι", (4, 8): "Α",
            (5, 3): "Π", (5, 4): "Ε", (5, 5): "", (5, 6): "Λ", (5, 7): "Α", (5, 8): "Σ",
            (6, 2): "Η", (6, 3): "Π", (6, 4): "Ε", (6, 5): "", (6, 6): "Ρ", (6, 7): "Ο", (6, 8): "Σ",
            (7, 4): "Ξ", (7, 5): "", (7, 6): "Ν", (7, 7): "Θ", (7, 8): "Η",
        }

        # Αριθμοί εκφώνησης – για ένδειξη στην αρχή κάθε λέξης
        numbers = {
            (0, 0): "1",
            (1, 0): "2",
            (2, 0): "3",
            (3, 0): "4",
            (4, 0): "5",
            (5, 0): "6",
            (6, 0): "7",
            (7, 0): "8",
        }

        # Προγεμισμένα γράμματα σε συγκεκριμένες θέσεις (δεν τροποποιούνται)
        pre_filled = {
            (0, 5): "Θ",
            (1, 5): "Ε",
            (2, 5): "Σ",
            (3, 5): "Σ",
            (4, 5): "Α",
            (5, 5): "Λ",
            (6, 5): "Ι",
            (7, 5): "Α",
        }

        # Δημιουργία του πλέγματος κελιών
        for r in range(rows):
            for c in range(cols):
                # Κάθε κελί είναι Frame με περίγραμμα
                cell = tk.Frame(grid_frame, width=40, height=40, bg="#ffffff", highlightbackground="black",
                                highlightthickness=1)
                cell.grid_propagate(False)
                cell.grid(row=r, column=c)

                # Αν είναι προγεμισμένο κελί
                if (r, c) in correct_answers:
                    # Αν είναι κελί με απάντηση (συμπληρώσιμο ή προγεμισμένο)
                    vcmd = (window.register(lambda s: len(s) <= 1 and (s == "" or s.isalpha())), "%P")
                    entry = tk.Entry(cell, width=2, justify="center", font=("Helvetica", 14), validate="key",
                                     validatecommand=vcmd)
                    entry.pack(expand=True)

                    # Αν το κελί είναι προγεμισμένο:
                    if (r, c) in pre_filled:
                        entry.insert(0, pre_filled[(r, c)])
                        entry.config(state="disabled", disabledforeground="black")

                    crossword_entries[(r, c)] = entry
                else:
                    # Αν δεν είναι μέρος λέξης → γκρι κελί
                    cell.configure(bg="#999999")

        # Τοποθέτηση αριθμών εκφώνησης
        for (r, c), num in numbers.items():
            label = tk.Label(grid_frame, text=num, bg="#ffffff", fg="blue", font=("Helvetica", 10, "bold"))
            label.place(in_=grid_frame, x=c * 40 + 2, y=r * 40 + 2)

        # Τοποθέτηση αριθμών εκφώνησης
        definitions_frame = tk.Frame(window, bg="#ffffcc")
        definitions_frame.pack(pady=10)

        # Τίτλος + Ερωτήσεις
        tk.Label(definitions_frame, text="ΟΡΙΖΟΝΤΙΑ:", font=("Helvetica", 14, "bold"), bg="#ffffcc").pack(
            anchor="w")
        horiz = [
            "1. Βουνό που χωρίζει τη Στερεά Ελλάδα από τη Θεσσαλία.",
            "2. Ο μεγαλύτερος ποταμός της Πελοποννήσου που εκβάλλει στο Ιόνιο πέλαγος.",
            "3. Βουνό της Θεσσαλίας που ονομάζεται και Κίσσαβος.",
            "4. Το βορειότερο ελληνικό νησί, απέναντι από την Καβάλα.",
            "5. Λίμνη της Αιτωλοακαρνανίας.",
            "6. Νομός της Μακεδονίας.",
            "7. Γεωγραφικό διαμέρισμα στα δυτικά της Ελλάδας.",
            "8. Πόλη της Θράκης και πρωτεύουσα της ομώνυμης Περιφερειακής Ενότητας."
        ]
        for q in horiz:
            tk.Label(definitions_frame, text=q, font=("Helvetica", 12), bg="#ffffcc").pack(anchor="w")

        # Συνάρτηση ελέγχου
        def check_crossword():
            # Θέσεις γραμμάτων ανά αριθμό ερώτησης
            number_to_cells = {
                "1": [(0, 4), (0, 6), (0, 7), (0, 8)],
                "2": [(1, 2), (1, 3), (1, 4), (1, 6), (1, 7), (1, 8)],
                "3": [(2, 4), (2, 6), (2, 7)],
                "4": [(3, 3), (3, 4), (3, 6), (3, 7)],
                "5": [(4, 1), (4, 2), (4, 3), (4, 4), (4, 6), (4, 7), (4, 8)],
                "6": [(5, 3), (5, 4), (5, 6), (5, 7), (5, 8)],
                "7": [(6, 2), (6, 3), (6, 4), (6, 6), (6, 7), (6, 8)],
                "8": [(7, 4), (7, 6), (7, 7), (7, 8)],
            }

            errors = []

            # Θέσεις γραμμάτων ανά αριθμό ερώτησης
            for number, cells in number_to_cells.items():
                word_has_error = False
                for (r, c) in cells:
                    entry = crossword_entries.get((r, c))
                    if not entry:
                        continue
                    user_value = entry.get().strip().upper()
                    expected_value = correct_answers.get((r, c), "")

                    if user_value != expected_value:
                        entry.config(fg="red")  # Αν λάθος → κόκκινο
                        word_has_error = True
                    else:
                        entry.config(fg="black")  # Αν σωστό → μαύρο
                if word_has_error:
                    errors.append(number)

            if errors:
                error_msg = ", ".join(sorted(set(errors), key=int))
                messagebox.showwarning("Λάθος", f"Υπάρχουν λάθη στις λέξεις με αριθμούς: {error_msg}.")
            else:
                messagebox.showinfo("Σωστά!", "Όλες οι απαντήσεις είναι σωστές!")
                window.grab_release()
                window.destroy()
                self.open_solved_exercises_menu()

        # Κουμπί "Έλεγχος"
        ttk.Button(window, text="Έλεγχος", command=check_crossword).pack(pady=20)

        # Κλείσιμο παραθύρου
        def on_close():
            window.grab_release()
            window.destroy()
            self.open_solved_exercises_menu()

        window.protocol("WM_DELETE_WINDOW", on_close)
        window.transient(self.root)
        window.grab_set()
        window.focus_force()

    def open_true_false_exercise(self, parent_window):
        # Απόκρυψη του παραθύρου μενού
        parent_window.grab_release()
        parent_window.withdraw()

        # Δημιουργία παραθύρου για την άσκηση
        window = tk.Toplevel(self.root)
        window.title("Άσκηση: Σωστό ή Λάθος")
        window.configure(bg="#ffffcc")
        self.center_window(window, 1200, 910)

        # Κύριο πλαίσιο περιεχομένου
        frame = tk.Frame(window, bg="#ffffcc")
        frame.pack(padx=20, pady=20)

        # Λίστα με ερωτήσεις Σ/Λ
        questions = [
            "1. Το Αιγαίο πέλαγος είναι το βαθύτερο.",
            "2. Η Ρόδος είναι το δεύτερο μεγαλύτερο νησί.",
            "3. Η Καστοριά βρίσκεται στη Μακεδονία.",
            "4.  Το 20% της χώρας μας καλύπτεται από δάση.",
            "5.  Οι λίμνες της Ελλάδας που έχουν μονίμως νερό είναι άνω των 80.",
            "6. Το Μαίναλο είναι βουνό της Πελοποννήσου.",
            "7. Η Ύδρα βρίσκεται στο Σαρωνικό κόλπο.",
            "8. Η Ελλάδα έχει δύο ενεργά ηφαίστεια.",
            "9.  Η μισή και άνω έκταση της χώρας μας καλλιεργείται.",
            "10.  Οι Παξοί βρίσκονται στο Ιόνιο πέλαγος."
        ]

        # Αντίστοιχες σωστές απαντήσεις: "Σ" ή "Λ"
        correct = ["Λ", "Λ", "Σ", "Σ", "Λ", "Σ", "Σ", "Λ", "Λ", "Λ"]

        user_vars = []  # Μεταβλητές για αποθήκευση των επιλογών του χρήστη

        # Δημιουργία στοιχείων για κάθε ερώτηση
        for i, q in enumerate(questions):
            q_frame = tk.Frame(frame, bg="#ffffcc")
            q_frame.pack(anchor="w", pady=8)

            # Εμφάνιση ερώτησης
            tk.Label(q_frame, text=q, font=("Helvetica", 13), bg="#ffffcc").pack(anchor="w")

            # Μεταβλητή για την απάντηση (Σ ή Λ)
            var = tk.StringVar(value="")
            user_vars.append(var)

            # Κουμπιά επιλογής (RadioButtons)
            opt_frame = tk.Frame(q_frame, bg="#ffffcc")
            opt_frame.pack(anchor="w", pady=(2, 0))

            ttk.Radiobutton(opt_frame, text="ΣΩΣΤΟ", variable=var, value="Σ").pack(side=tk.LEFT, padx=5)
            ttk.Radiobutton(opt_frame, text="ΛΑΘΟΣ", variable=var, value="Λ").pack(side=tk.LEFT, padx=5)

        def check_answers():
            wrong_numbers = []
            for i, var in enumerate(user_vars):
                if var.get() != correct[i]:
                    wrong_numbers.append(str(i + 1))  # Καταγραφή ερωτήσεων με λάθος

            if wrong_numbers:
                messagebox.showwarning("Λάθος",
                                       f"Υπάρχουν λάθη στις ερωτήσεις: {', '.join(wrong_numbers)}. Δοκίμασε ξανά.")
            else:
                messagebox.showinfo("Μπράβο!", "Όλες οι απαντήσεις είναι σωστές!")
                window.grab_release()
                window.destroy()
                self.open_solved_exercises_menu()

        # Καταγραφή ερωτήσεων με λάθος
        ttk.Button(window, text="Έλεγχος Απαντήσεων", command=check_answers).pack(pady=20)

        # Καταγραφή ερωτήσεων με λάθος
        def on_close():
            window.grab_release()
            window.destroy()
            self.open_solved_exercises_menu()

        window.protocol("WM_DELETE_WINDOW", on_close)
        window.transient(self.root)
        window.grab_set()
        window.focus_force()

    def open_true_false_exercise_2(self, parent_window):
        # Απόκρυψη και αποδέσμευση του παραθύρου μενού
        parent_window.grab_release()
        parent_window.withdraw()

        # Δημιουργία νέου παραθύρου για την άσκηση Σωστό/Λάθος
        window = tk.Toplevel(self.root)
        window.title("Άσκηση: Σωστό ή Λάθος")
        window.configure(bg="#ffffcc")
        self.center_window(window, 1200, 910)

        frame = tk.Frame(window, bg="#ffffcc")
        frame.pack(padx=20, pady=20)

        questions = [
            "1. Η Κάσος ανήκει στα Δωδεκάνησα.",
            "2. Τα Αθαμανικά όρη είναι οροσειρά της Πίνδου.",
            "3. Ο Μύρτος είναι παραλία της Ζακύνθου.",
            "4.   Η Φλώρινα είναι στη Στερεά Ελλάδα.",
            "5.  Ο ποταμός Νέστος εκβάλλει στο Ιόνιο Πέλαγος.",
            "6.  Τα Κύθηρα είναι νησί του Σαρωνικού.",
            "7. Ο Βόλος είναι λιμάνι στον Παγασητικό κόλπο.",
            "8.  Η Βιστωνίδα είναι η βαθύτερη λίμνη της Ελλάδας.",
            "9.  Η Γαύδος είναι το ανατολικότερο άκρο της Ελλάδας.",
            "10.   Ο Γράμμος είναι στη Θεσσαλία."
        ]

        correct = ["Σ", "Σ", "Λ", "Λ", "Λ", "Λ", "Σ", "Λ", "Λ", "Λ"]

        user_vars = []  # Λίστα μεταβλητών που κρατούν τις επιλογές του χρήστη

        for i, q in enumerate(questions):
            q_frame = tk.Frame(frame, bg="#ffffcc")
            q_frame.pack(anchor="w", pady=8)

            # Εμφάνιση ερώτησης
            tk.Label(q_frame, text=q, font=("Helvetica", 13), bg="#ffffcc").pack(anchor="w")

            # Μεταβλητή που κρατά την επιλογή για κάθε ερώτηση
            var = tk.StringVar(value="")
            user_vars.append(var)

            # Πλαίσιο για τα κουμπιά ΣΩΣΤΟ / ΛΑΘΟΣ
            opt_frame = tk.Frame(q_frame, bg="#ffffcc")
            opt_frame.pack(anchor="w", pady=(2, 0))

            # Πλαίσιο για τα κουμπιά ΣΩΣΤΟ / ΛΑΘΟΣ
            ttk.Radiobutton(opt_frame, text="ΣΩΣΤΟ", variable=var, value="Σ").pack(side=tk.LEFT, padx=5)
            ttk.Radiobutton(opt_frame, text="ΛΑΘΟΣ", variable=var, value="Λ").pack(side=tk.LEFT, padx=5)

        def check_answers():
            wrong_numbers = []  # Ερωτήσεις στις οποίες ο χρήστης απάντησε λάθος
            # Σύγκριση απαντήσεων με τις σωστές
            for i, var in enumerate(user_vars):
                if var.get() != correct[i]:
                    wrong_numbers.append(str(i + 1))

            # Αν υπάρχουν λάθη, ειδοποίηση με αριθμούς
            if wrong_numbers:
                messagebox.showwarning("Λάθος",
                                       f"Υπάρχουν λάθη στις ερωτήσεις: {', '.join(wrong_numbers)}. Δοκίμασε ξανά.")
            else:
                # Αν όλες είναι σωστές
                messagebox.showinfo("Μπράβο!", "Όλες οι απαντήσεις είναι σωστές!")
                window.grab_release()
                window.destroy()
                self.open_solved_exercises_menu()

        ttk.Button(window, text="Έλεγχος Απαντήσεων", command=check_answers).pack(pady=20)

        def on_close():
            window.grab_release()
            window.destroy()
            self.open_solved_exercises_menu()

        window.protocol("WM_DELETE_WINDOW", on_close)
        window.transient(self.root)  # Το παράθυρο παραμένει πάνω από το κυρίως
        window.grab_set()  # Το παράθυρο παραμένει πάνω από το κυρίως
        window.focus_force()






class PDFSolutionViewer:
    def __init__(self, parent, pdf_path, title="PDF Solution", width=1200, height=910, bg="#ffffcc"):
        self.parent = parent
        self.pdf_path = pdf_path
        self.zoom_factor = 2.0
        self.solution_images = []
        self.window = tk.Toplevel(parent)
        self.window.title(title)
        self.window.configure(bg=bg)
        self.center_window(self.window, width, height)

        # Top frame με κουμπιά zoom
        top_frame = tk.Frame(self.window, bg=bg)
        top_frame.pack(pady=10)
        button_container = tk.Frame(top_frame, bg=bg)
        button_container.pack(anchor="center")
        ttk.Button(button_container, text="Zoom In ➕", command=lambda: self.adjust_zoom(0.5)).pack(side=tk.LEFT, padx=10)
        ttk.Button(button_container, text="Zoom Out ➖", command=lambda: self.adjust_zoom(-0.5)).pack(side=tk.LEFT, padx=10)

        # Canvas + scrollbar
        self.canvas = tk.Canvas(self.window, bg="#ffffff")
        self.scrollbar = ttk.Scrollbar(self.window, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = tk.Frame(self.canvas, bg="#ffffff")
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        # Bindings για Ctrl+wheel zoom
        self._bind_zoom_events()

        # Κλείσιμο
        self.window.protocol("WM_DELETE_WINDOW", self.on_close)
        self.window.transient(parent)
        self.window.grab_set()

        # Φόρτωση PDF
        self.render_pdf()

    def center_window(self, win, w, h):
        win.update_idletasks()
        screen_w = win.winfo_screenwidth()
        screen_h = win.winfo_screenheight()
        x = (screen_w // 2) - (w // 2)
        y = (screen_h // 2) - (h // 2)
        win.geometry(f"{w}x{h}+{x}+{y}")

    def _bind_zoom_events(self):
        self.canvas.bind_all("<MouseWheel>", self._on_ctrl_wheel)
        self.canvas.bind_all("<Button-4>", self._on_ctrl_wheel)
        self.canvas.bind_all("<Button-5>", self._on_ctrl_wheel)

    def _unbind_zoom_events(self):
        self.canvas.unbind_all("<MouseWheel>")
        self.canvas.unbind_all("<Button-4>")
        self.canvas.unbind_all("<Button-5>")

    def _on_ctrl_wheel(self, event):
        if event.state & 0x0004:  # Ctrl πατημένο
            if hasattr(event, "delta") and event.delta:
                if event.delta > 0:
                    self.adjust_zoom(0.5)
                elif event.delta < 0:
                    self.adjust_zoom(-0.5)
            else:
                if event.num == 4:
                    self.adjust_zoom(0.5)
                elif event.num == 5:
                    self.adjust_zoom(-0.5)

    def adjust_zoom(self, delta):
        self.zoom_factor = max(0.5, min(5.0, self.zoom_factor + delta))
        self.render_pdf()

    def render_pdf(self):
        try:
            doc = fitz.open(self.pdf_path)
        except Exception as e:
            tk.Label(self.scrollable_frame, text=f"Σφάλμα: {e}", font=("Helvetica", 14), fg="red").pack()
            return

        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
        self.solution_images.clear()

        matrix = fitz.Matrix(self.zoom_factor, self.zoom_factor)
        for page_num in range(len(doc)):
            try:
                page = doc.load_page(page_num)
                pix = page.get_pixmap(matrix=matrix)
                img_data = pix.tobytes("png")
                image = Image.open(io.BytesIO(img_data))
                photo = ImageTk.PhotoImage(image)
                self.solution_images.append(photo)
                label = tk.Label(self.scrollable_frame, image=photo, bg="#ffffff")
                label.pack(pady=10)
            except Exception as e:
                print(f"Σφάλμα στη σελίδα {page_num}: {e}")

    def on_close(self):
        self._unbind_zoom_events()
        self.window.destroy()



class GeographyExercisesSolution:
    def __init__(self, root, app):
        self.root = root
        self.app = app  # για να μπορεί να καλέσει π.χ. create_initial_options_screen()

    def center_window(self, window, width, height):
        screen_w = window.winfo_screenwidth()
        screen_h = window.winfo_screenheight()
        x = (screen_w - width) // 2
        y = (screen_h - height) // 2
        window.geometry(f"{width}x{height}+{x}+{y}")

    def open_solved_exercises_menu_solution(self):
        # Δημιουργία νέου παραθύρου για το μενού ασκήσεων με λύσεις
        menu_window = tk.Toplevel(self.root)  # Το παράθυρο παραμένει πάνω από το κυρίως
        menu_window.title("Ασκήσεις Γεωγραφίας")
        menu_window.configure(bg="#ffffcc")
        self.center_window(menu_window, 1200, 910)  # Κεντράρισμα παραθύρου στην οθόνη

        tk.Label(menu_window, text="Επιλέξτε μία από τις ασκήσεις με λύση:",
                 font=("Helvetica", 20), bg="#ffffcc", fg="blue").pack(pady=20)

        exercise_frame = tk.Frame(menu_window, bg="#ffffcc")
        exercise_frame.pack(pady=10)

        ttk.Button(exercise_frame, text="ΑΣΚΗΣΗ ΑΝΤΙΣΤΟΙΧΙΣΗΣ-1", style="Custom.TButton",
                   command=lambda mw=menu_window: PDFSolutionViewer(self.root, "ΑΝΤΙΣΤΟΙΧΙΣΗ-1.pdf", title="Λύση Άσκησης Αντιστοίχισης")
                   ).pack(pady=10, fill=tk.X)

        ttk.Button(exercise_frame, text="ΑΣΚΗΣΗ ΑΝΤΙΣΤΟΙΧΙΣΗΣ-2", style="Custom.TButton",
                   command=lambda mw=menu_window: PDFSolutionViewer(self.root,  "ΑΝΤΙΣΤΟΙΧΙΣΗ-2.pdf",
                                                                    title="Λύση Άσκησης Αντιστοίχισης 2")
                   ).pack(pady=10, fill=tk.X)

        ttk.Button(exercise_frame, text="ΔΙΑΓΡΑΦΗ", style="Custom.TButton",
                   command=lambda mw=menu_window: PDFSolutionViewer(self.root,  "ΔΙΑΓΡΑΦΗ.pdf", title="ΔΙΑΓΡΑΦΗ")
                   ).pack(pady=10, fill=tk.X)

        ttk.Button(exercise_frame, text="ΕΥΡΕΣΗ ΝΗΣΙΩΝ", style="Custom.TButton",
                   command=lambda mw=menu_window: PDFSolutionViewer(self.root,  "ΕΥΡΕΣΗ ΝΗΣΙΩΝ.pdf",
                                                                    title="ΕΥΡΕΣΗ ΝΗΣΙΩΝ")
                   ).pack(pady=10, fill=tk.X)

        ttk.Button(exercise_frame, text="ΕΥΡΕΣΗ ΠΟΛΕΩΝ", style="Custom.TButton",
                   command=lambda mw=menu_window: PDFSolutionViewer(self.root,  "ΕΥΡΕΣΗ ΠΟΛΕΩΝ.pdf",
                                                                    title="ΕΥΡΕΣΗ ΠΟΛΕΩΝ")
                   ).pack(pady=10, fill=tk.X)

        ttk.Button(exercise_frame, text="ΣΤΑΥΡΟΛΕΞΟ-1", style="Custom.TButton",
                   command=lambda mw=menu_window: PDFSolutionViewer(self.root,  "ΣΤΑΥΡΟΛΕΞΟ-1.pdf",
                                                                    title="ΣΤΑΥΡΟΛΕΞΟ-1")
                   ).pack(pady=10, fill=tk.X)

        ttk.Button(exercise_frame, text="ΣΤΑΥΡΟΛΕΞΟ-2", style="Custom.TButton",
                   command=lambda mw=menu_window: PDFSolutionViewer(self.root,  "ΣΤΑΥΡΟΛΕΞΟ-2.pdf",
                                                                    title="ΣΤΑΥΡΟΛΕΞΟ-2")
                   ).pack(pady=10, fill=tk.X)

        ttk.Button(exercise_frame, text="ΣΥΜΠΛΗΡΩΣΗ ΚΕΝΩΝ", style="Custom.TButton",
                   command=lambda mw=menu_window: PDFSolutionViewer(self.root,"ΣΥΜΠΛΗΡΩΣΗ ΚΕΝΩΝ.pdf",
                                                                    title="ΣΥΜΠΛΗΡΩΣΗ ΚΕΝΩΝ")
                   ).pack(pady=10, fill=tk.X)

        ttk.Button(exercise_frame, text="ΣΩΣΤΟ-ΛΑΘΟΣ-1", style="Custom.TButton",
                   command=lambda mw=menu_window: PDFSolutionViewer(self.root, "ΣΩΣΤΟ-ΛΑΘΟΣ-1.pdf",
                                                                    title="ΣΩΣΤΟ-ΛΑΘΟΣ-1")
                   ).pack(pady=10, fill=tk.X)

        ttk.Button(exercise_frame, text="ΣΩΣΤΟ-ΛΑΘΟΣ-2", style="Custom.TButton",
                   command=lambda mw=menu_window: PDFSolutionViewer(self.root,  "ΣΩΣΤΟ-ΛΑΘΟΣ-2.pdf",
                                                                    title="ΣΩΣΤΟ-ΛΑΘΟΣ-2")
                   ).pack(pady=10, fill=tk.X)

        def on_close():
            menu_window.grab_release()
            menu_window.destroy()
            self.app.create_initial_options_screen() # Επιστροφή στην αρχική οθόνη επιλογών

        ttk.Button(menu_window, text="Κλείσιμο", command=on_close, style="Custom.TButton").pack(pady=20)


        menu_window.transient(self.root)  # Το παράθυρο παραμένει πάνω από το κεντρικό
        menu_window.grab_set() # Αποκλείει πρόσβαση σε άλλα παράθυρα μέχρι να κλείσει
        menu_window.focus_force() # Αποκλείει πρόσβαση σε άλλα παράθυρα μέχρι να κλείσει
        menu_window.protocol("WM_DELETE_WINDOW", on_close)  # Αν ο χρήστης πατήσει το Χ, ενεργοποιεί το on_close

    def _open_solution(self, pdf_filename, title):
        PDFSolutionViewer(self.root, pdf_filename, title=title)


class MapViewerWindow:
    def __init__(self, parent, pdf_path, title="Χάρτης", width=1200, height=910, bg="#ffffcc"):
        self.parent = parent
        self.pdf_path = pdf_path
        self.zoom_factor = [2.0]
        self.solution_images = []

        self.window = tk.Toplevel(parent)
        self.window.title(title)
        self.window.configure(bg=bg)
        self.center_window(self.window, width, height)

        top_frame = tk.Frame(self.window, bg=bg)
        top_frame.pack(pady=10)
        zoom_controls = tk.Frame(top_frame, bg=bg)
        zoom_controls.pack(anchor="center")
        ttk.Button(zoom_controls, text="Zoom In ➕", command=lambda: adjust_zoom(0.5)).pack(side=tk.LEFT, padx=10)
        ttk.Button(zoom_controls, text="Zoom Out ➖", command=lambda: adjust_zoom(-0.5)).pack(side=tk.LEFT, padx=10)

        # Canvas με scrollbars
        self.canvas = tk.Canvas(self.window, bg="#ffffff")
        v_scroll = ttk.Scrollbar(self.window, orient="vertical", command=self.canvas.yview)
        h_scroll = ttk.Scrollbar(self.window, orient="horizontal", command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)

        v_scroll.pack(side="right", fill="y")
        h_scroll.pack(side="bottom", fill="x")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.scrollable_frame = tk.Frame(self.canvas, bg="#ffffff")
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.scrollable_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))

        # Φόρτωση πρώτης σελίδας PDF
        try:
            doc = fitz.open(self.pdf_path)
            self.page = doc.load_page(0)
        except Exception as e:
            tk.Label(self.scrollable_frame, text=f"Σφάλμα: {e}", font=("Helvetica", 14), fg="red").pack()
            return

        self.image_label = tk.Label(self.scrollable_frame, bg="#ffffff")
        self.image_label.pack(pady=10)

        def render_fast_zoom():
            matrix = fitz.Matrix(self.zoom_factor[0], self.zoom_factor[0])
            pix = self.page.get_pixmap(matrix=matrix)
            img_data = pix.tobytes("png")
            image = Image.open(io.BytesIO(img_data))
            photo = ImageTk.PhotoImage(image)
            self.solution_images.clear()
            self.solution_images.append(photo)
            self.image_label.config(image=photo)
            self.image_label.image = photo

        def adjust_zoom(delta):
            self.zoom_factor[0] = max(0.5, min(5.0, self.zoom_factor[0] + delta))
            render_fast_zoom()

        def on_ctrl_wheel(event):
            if event.state & 0x0004:
                if hasattr(event, "delta") and event.delta:
                    if event.delta > 0:
                        adjust_zoom(0.5)
                    elif event.delta < 0:
                        adjust_zoom(-0.5)
                else:
                    if event.num == 4:
                        adjust_zoom(0.5)
                    elif event.num == 5:
                        adjust_zoom(-0.5)

        self.canvas.bind_all("<MouseWheel>", on_ctrl_wheel)
        self.canvas.bind_all("<Button-4>", on_ctrl_wheel)
        self.canvas.bind_all("<Button-5>", on_ctrl_wheel)

        render_fast_zoom()

        def on_close():
            self.canvas.unbind_all("<MouseWheel>")
            self.canvas.unbind_all("<Button-4>")
            self.canvas.unbind_all("<Button-5>")
            self.window.destroy()

        self.window.protocol("WM_DELETE_WINDOW", on_close)
        self.window.transient(parent)
        self.window.grab_set()

    def center_window(self, win, w, h):
        win.update_idletasks()
        screen_w = win.winfo_screenwidth()
        screen_h = win.winfo_screenheight()
        x = (screen_w // 2) - (w // 2)
        y = (screen_h // 2) - (h // 2)
        win.geometry(f"{w}x{h}+{x}+{y}")



class MapsMenu:
    def __init__(self, root, app):
        self.root = root
        self.app = app  # για να επιστρέφει στην αρχική οθόνη

    def center_window(self, window, width, height):
        window.update_idletasks()
        sw, sh = window.winfo_screenwidth(), window.winfo_screenheight()
        x = (sw - width) // 2
        y = (sh - height) // 2
        window.geometry(f"{width}x{height}+{x}+{y}")

    def open_maps(self):
        menu_window = tk.Toplevel(self.root)
        menu_window.title("Χάρτες Ελλάδας")
        menu_window.configure(bg="#ffffcc")
        self.center_window(menu_window, 1200, 910)

        tk.Label(menu_window, text="Επιλέξτε χάρτη:", font=("Helvetica", 20), bg="#ffffcc", fg="blue").pack(pady=20)
        frame = tk.Frame(menu_window, bg="#ffffcc")
        frame.pack(pady=10)

        ttk.Button(frame, text="ΠΟΛΙΤΙΚΟΣ ΧΑΡΤΗΣ ΤΗΣ ΕΛΛΑΔΑΣ", style="Custom.TButton",
                   command=lambda: MapViewerWindow(self.root, "7.pdf", "Πολιτικός Χάρτης")).pack(pady=10, fill=tk.X)
        ttk.Button(frame, text="ΓΕΩΦΥΣΙΚΟΣ ΧΑΡΤΗΣ ΤΗΣ ΕΛΛΑΔΑΣ", style="Custom.TButton",
                   command=lambda: MapViewerWindow(self.root, "8.pdf", "Γεωφυσικός Χάρτης")).pack(pady=10, fill=tk.X)

        def on_close():
            menu_window.grab_release()
            menu_window.destroy()
            self.app.create_initial_options_screen()

        ttk.Button(menu_window, text="Κλείσιμο", command=on_close, style="Custom.TButton").pack(pady=20)
        menu_window.protocol("WM_DELETE_WINDOW", on_close)
        menu_window.transient(self.root)
        menu_window.grab_set()
        menu_window.focus_force()



class QuizApp:
    def __init__(self, root):
        # Αρχικοποίηση της κύριας κλάσης της εφαρμογής
        self.root = root
        self.root.title("Εκπαιδευτικό Λογισμικό στη Γεωγραφία")
        self.total_questions = 14 # Σύνολο ερωτήσεων στο quiz
        self.center_window(self.root, 1200, 850)  # Κεντράρισμα παραθύρου
        self.root.configure(bg="#ffffcc") # Χρώμα φόντου
        # Μεταβλητές χρήστη
        self.username = tk.StringVar()
        self.start_time = 0
        self.satisfaction = tk.StringVar()
        self.recommendations = tk.StringVar()
        pygame.mixer.init()

        # Εκκίνηση του συστήματος ήχου
        self.correct_sound = pygame.mixer.Sound("correct-156911.mp3")
        self.wrong_sound = pygame.mixer.Sound("wrong-answer-129254.mp3")
        self.error_sound = pygame.mixer.Sound("error-8-206492.mp3")

        # Δημιουργία αρχικής οθόνης επιλογών
        self.quiz_screen = None
        self.geography_exercises = GeographyExercises(self.root, self)  # <-- Πρώτα αυτό
        self.geography_solutions = GeographyExercisesSolution(self.root, self)
        self.maps_menu = MapsMenu(self.root, self)
        self.create_initial_options_screen()

    def center_window(self, window, width, height):
        screen_width = window.winfo_screenwidth()
        screen_height = window.winfo_screenheight()
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        window.geometry(f"{width}x{height}+{x}+{y}")

    def create_initial_options_screen(self):
        self.root.protocol("WM_DELETE_WINDOW", self.root.destroy)  # κλείσιμο app από Χ
        # Καθαρισμός της οθόνης πριν την εμφάνιση νέου περιεχομένου
        self.clear_screen()
        # Ρύθμιση εμφάνισης για τα κουμπιά
        style = ttk.Style()
        style.configure('Custom.TButton', font=('Helvetica', 16), padding=10)

        # Ετικέτα υποδοχής (τίτλος)
        welcome_label = tk.Label(
            self.root,
            text="ΚΑΛΩΣ ΗΡΘΑΤΕ ΣΤΟ QUIZ ΓΕΩΓΡΑΦΙΑΣ",
            font=("Helvetica", 30, "bold"),
            bg="#ffffcc",
            fg="blue"
        )
        welcome_label.pack(pady=(20, 10))

        # Ετικέτα οδηγιών επιλογής
        instruction_label = tk.Label(
            self.root,
            text="ΕΠΙΛΕΞΤΕ ΕΝΑΝ ΑΠΟ ΤΟΥΣ ΤΡΟΠΟΥΣ ΔΙΔΑΣΚΑΛΙΑΣ",
            font=("Helvetica", 22),
            bg="#ffffcc",
            fg="black"
        )
        instruction_label.pack(pady=(0, 20))

        # Κύριο πλαίσιο που θα περιέχει τα κουμπιά και την εικόνα
        main_frame = tk.Frame(self.root, bg="#ffffcc")
        main_frame.pack(expand=True, fill=tk.BOTH, padx=20, pady=20)

        # Πλαίσιο κουμπιών στην αριστερή πλευρά
        button_frame = tk.Frame(main_frame, bg="#ffffcc")
        button_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(50, 0), pady=10)

        # Κουμπί για προβολή μόνο κειμένου (PDF ή TXT)
        button1 = ttk.Button(button_frame, text="ΚΕΙΜΕΝΟ", style="Custom.TButton",
                             command=self.open_action1_window)
        button1.pack(pady=10, fill=tk.X)

        # Κουμπί για προβολή κειμένου και audiobook (MP3)
        button2 = ttk.Button(button_frame, text="ΚΕΙΜΕΝΟ & AUDIOBOOK", style="Custom.TButton",
                             command=self.open_action2_window)
        button2.pack(pady=10, fill=tk.X)

        # Κουμπί για αναπαραγωγή εκπαιδευτικού βίντεο
        button3 = ttk.Button(button_frame, text="VIDEO", style="Custom.TButton",
                             command=self.open_action3_window)
        button3.pack(pady=10, fill=tk.X)

        # Κουμπί για μετάβαση στο quiz
        ttk.Button(button_frame, text="QUIZ", command=self.open_quiz_screen, style="Custom.TButton").pack(pady=(10, 0), fill=tk.X)


        # Κουμπί για ασκήσεις χωρίς λύσεις
        ttk.Button(button_frame,text="Ασκήσεις Γεωγραφίας",command=self.geography_exercises.open_solved_exercises_menu,style="Custom.TButton").pack(pady=(10, 0), fill=tk.X)

        # Κουμπί για ασκήσεις με λύσεις
        ttk.Button(button_frame, text="Ασκήσεις με λύσεις", style="Custom.TButton",
                   command=self.geography_solutions.open_solved_exercises_menu_solution).pack(pady=10, fill=tk.X)

        # Κουμπί για προβολή χαρτών
        ttk.Button(button_frame, text="ΧΑΡΤΕΣ", style="Custom.TButton",
                   command=self.maps_menu.open_maps).pack(pady=(10, 0), fill=tk.X)

        # Φόρτωση και εμφάνιση εικόνας στη δεξιά πλευρά
        import os
        image_path = os.path.join(os.path.dirname(__file__), "1.PNG")
        try:
            right_image = Image.open(image_path)
            right_image = right_image.resize((600, 600))
            right_photo = ImageTk.PhotoImage(right_image)

            right_image_label = tk.Label(main_frame, image=right_photo, bg="#ffffcc")
            right_image_label.image = right_photo # Διατήρηση αναφοράς στην εικόνα
            right_image_label.pack(side=tk.RIGHT, padx=(0, 50), pady=10)
        except Exception as e:
            print(f"Δεν ήταν δυνατή η φόρτωση της εικόνας από το path '{image_path}': {e}")



    def open_action1_window(self):
        file_path = "ΓΕΩΓΡΑΦΙΑ ΤΗΣ ΕΛΛΑΔΑΣ.pdf"
        viewer = PDFViewerWindow(self.root, file_path, title="Ενέργεια 1 - PDF/TXT")

    def open_action2_window(self):
        pdf_path = "ΓΕΩΓΡΑΦΙΑ ΤΗΣ ΕΛΛΑΔΑΣ.pdf"
        mp3_path = "audio.mp3"
        viewer = AudioPDFViewerWindow(self.root, pdf_path, mp3_path, title="Ενέργεια 2 - PDF/TXT & MP3 Player")
        # Αν θες να κρατάς αναφορές:
        if not hasattr(self, "audio_pdf_viewers"):
            self.audio_pdf_viewers = []
        self.audio_pdf_viewers.append(viewer)

    def open_action3_window(self):
        video_path = "Γεωγραφία_της_Ελλάδας_Παρουσίαση.mp4"
        viewer = VideoPlayerWindow(self.root, video_path, title="Ενέργεια 3 - Video VLC")
        if not hasattr(self, "video_viewers"):
            self.video_viewers = []
        self.video_viewers.append(viewer)

    def open_quiz_screen(self):
        if self.quiz_screen:
            self.quiz_screen.clear_screen()
            self.quiz_screen = None

        self.quiz_screen = QuizScreen(self.root, self)

    def open_action_window(self, action_name):
        # Δημιουργεί ένα νέο απλό παράθυρο με βάση το όνομα της ενέργειας που δίνεται ως παράμετρος
        action_window = tk.Toplevel(self.root)
        action_window.title(action_name)
        action_window.configure(bg="#ffffcc")
        self.center_window(action_window, 800, 600) # Κεντράρισμα παραθύρου

        # Εμφανίζει απλά το όνομα της ενέργειας ως τίτλο μέσα στο παράθυρο
        label = tk.Label(
            action_window,
            text=f"Επιλέξατε: {action_name}",
            font=("Helvetica", 18),
            bg="#ffffcc"
        )
        label.pack(pady=30)

        # Κουμπί για κλείσιμο του παραθύρου
        ttk.Button(
            action_window,
            text="Κλείσιμο",
            command=action_window.destroy,
            style="Custom.TButton"
        ).pack(pady=20)

        # Ορίζει τη σχέση γονικού-θυγατρικού παραθύρου
        action_window.transient(self.root)
        action_window.grab_set()

    def clear_screen(self):
        # Διαγράφει όλα τα widgets από το κύριο παράθυρο (self.root)
        for widget in self.root.winfo_children():
            widget.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = QuizApp(root)
    root.mainloop()
