import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path
import json

from deepface import DeepFace
from PIL import Image, ImageTk, ImageDraw


def make_json_serializable(obj):
    """Helper pentru json.dumps – convertește tipuri numpy etc."""
    try:
        if hasattr(obj, "item"):
            return obj.item()
    except Exception:
        pass
    return str(obj)

class DeepFaceGalleryApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("DeepFace Gallery Analyzer")

        self.folder_path: Path | None = None
        self.image_paths: list[Path] = []
        self.results: dict[str, dict] = {}

        # pentru a nu fi colectate imaginile de garbage collector
        self.photo_refs: list[ImageTk.PhotoImage] = []

        # ---------- Layout sus: butoane ----------
        top_frame = tk.Frame(root)
        top_frame.pack(fill="x", padx=10, pady=5)

        tk.Button(top_frame, text="Select folder",
                  command=self.select_folder).pack(side="left", padx=3)

        tk.Button(top_frame, text="Analyze all images",
                  command=self.analyze_all).pack(side="left", padx=3)

        tk.Button(top_frame, text="Save results",
                  command=self.save_results).pack(side="left", padx=3)

        tk.Button(top_frame, text="Verify 2 selected images",
                  command=self.verify_selected).pack(side="left", padx=3)

        # ---------- Layout jos: stânga listă fișiere, dreapta galerie imagini ----------
        main_frame = tk.Frame(root)
        main_frame.pack(fill="both", expand=True, padx=10, pady=5)

        # STÂNGA: listbox cu imagini (pentru verificare)
        left_frame = tk.Frame(main_frame)
        left_frame.pack(side="left", fill="y")

        tk.Label(left_frame, text="Images in folder (select 2 for verify):").pack(anchor="w")

        self.listbox = tk.Listbox(left_frame, width=40, height=25, selectmode="extended")
        self.listbox.pack(side="left", fill="y")

        scrollbar = tk.Scrollbar(left_frame, orient="vertical", command=self.listbox.yview)
        scrollbar.pack(side="left", fill="y")
        self.listbox.config(yscrollcommand=scrollbar.set)

        # DREAPTA: galerie imagini + analiză (scrollabilă)
        right_frame = tk.Frame(main_frame)
        right_frame.pack(side="left", fill="both", expand=True, padx=(10, 0))

        tk.Label(right_frame, text="Gallery (image + analysis):").pack(anchor="w")

        self.canvas = tk.Canvas(right_frame)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.canvas.bind("<Enter>", self._bind_to_mousewheel)
        self.canvas.bind("<Leave>", self._unbind_from_mousewheel)

        self.gallery_scrollbar = tk.Scrollbar(
            right_frame, orient="vertical", command=self.canvas.yview
        )
        self.gallery_scrollbar.pack(side="left", fill="y")
        self.canvas.configure(yscrollcommand=self.gallery_scrollbar.set)

        # frame intern în canvas
        self.gallery_frame = tk.Frame(self.canvas)
        self.canvas.create_window((0, 0), window=self.gallery_frame, anchor="nw")

        # actualizează scrollregion când conținutul se schimbă
        self.gallery_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        # mesaj inițial
        self.add_info_label("Select a folder and click 'Analyze all images'.")

    # ---------- Funcții utilitare ----------

    def add_info_label(self, text: str):
        lbl = tk.Label(self.gallery_frame, text=text, justify="left")
        lbl.pack(anchor="w", padx=5, pady=5)

    def clear_gallery(self):
        for widget in self.gallery_frame.winfo_children():
            widget.destroy()
        self.photo_refs.clear()

    def add_image_panel(self, img_path: Path, result: dict | None):
        """Adaugă un card cu imagine + analiză dedesubt (cu bounding box dacă există)."""
        card = tk.Frame(self.gallery_frame, bd=1, relief="solid", padx=5, pady=5)
        card.pack(fill="x", pady=4, padx=4)

        # imagine
        try:
            img = Image.open(img_path)
            orig_w, orig_h = img.size  # dimensiuni originale

            # dacă avem rezultat cu regiune, desenăm bounding box
            if result is not None and isinstance(result, dict) and "region" in result:
                region = result["region"]
                try:
                    x = region.get("x", 0)
                    y = region.get("y", 0)
                    w = region.get("w", 0)
                    h = region.get("h", 0)

                    # redimensionăm imaginea (păstrând proporțiile)
                    max_w, max_h = 200, 150
                    img.thumbnail((max_w, max_h))
                    new_w, new_h = img.size

                    # factori de scalare
                    scale_x = new_w / float(orig_w)
                    scale_y = new_h / float(orig_h)

                    # coordonate în imaginea redimensionată
                    x1 = int(x * scale_x)
                    y1 = int(y * scale_y)
                    x2 = int((x + w) * scale_x)
                    y2 = int((y + h) * scale_y)

                    # desenăm bounding box
                    draw = ImageDraw.Draw(img)
                    draw.rectangle([x1, y1, x2, y2], outline="red", width=3)
                except Exception:
                    # dacă ceva e ciudat la coordonate, măcar afișăm imaginea
                    img.thumbnail((200, 150))
            else:
                # fără rezultat / regiune -> doar redimensionăm imaginea
                max_w, max_h = 200, 150
                img.thumbnail((max_w, max_h))

            photo = ImageTk.PhotoImage(img)
            self.photo_refs.append(photo)  # păstrăm referința

            img_label = tk.Label(card, image=photo)
            img_label.pack(side="left", padx=5)

        except Exception as e:
            img_label = tk.Label(card, text=f"Cannot load image\n{e}", fg="red")
            img_label.pack(side="left", padx=5)

        # analiză
        text_frame = tk.Frame(card)
        text_frame.pack(side="left", fill="both", expand=True, padx=5)

        tk.Label(
            text_frame,
            text=str(img_path.name),
            font=("TkDefaultFont", 10, "bold")
        ).pack(anchor="w")

        if result is None:
            tk.Label(text_frame, text="Not analyzed yet.").pack(anchor="w")
            return

        # dacă e eroare, o afișăm
        if "error" in result:
            tk.Label(text_frame, text=f"Error: {result['error']}", fg="red").pack(anchor="w")
        else:
            age = result.get("age", "?")
            gender = result.get("dominant_gender", "?")
            emotion = result.get("dominant_emotion", "?")
            race = result.get("dominant_race", "?")

            summary = f"Age: {age}\nGender: {gender}\nEmotion: {emotion}\nRace: {race}"
            tk.Label(text_frame, text=summary, justify="left").pack(anchor="w")

        # buton pentru detalii complete (JSON)
        tk.Button(
            text_frame,
            text="Show full details",
            command=lambda r=result, p=img_path: self.show_full_details(p, r)
        ).pack(anchor="w", pady=(4, 0))

    def _bind_to_mousewheel(self, event):
        # când intră mouse-ul în canvas, începem să ascultăm de rotiță
        self.canvas.bind_all("<MouseWheel>", self.on_mousewheel)

    def _unbind_from_mousewheel(self, event):
        # când iese mouse-ul din canvas, nu mai ascultăm de rotiță
        self.canvas.unbind_all("<MouseWheel>")

    def on_mousewheel(self, event):
        """Scroll vertical în galerie (Windows)."""
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def show_full_details(self, img_path: Path, result: dict):
        pretty = json.dumps(result, indent=2, ensure_ascii=False, default=make_json_serializable)
        top = tk.Toplevel(self.root)
        top.title(f"Details – {img_path.name}")
        txt = tk.Text(top, wrap="word", width=80, height=30)
        txt.pack(fill="both", expand=True)
        txt.insert("1.0", pretty)

    # ---------- Acțiuni GUI ----------

    def select_folder(self):
        folder = filedialog.askdirectory(title="Select folder with images")
        if not folder:
            return

        self.folder_path = Path(folder)
        self.image_paths.clear()
        self.listbox.delete(0, tk.END)
        self.results.clear()
        self.clear_gallery()

        exts = {".jpg", ".jpeg", ".png", ".bmp", ".gif"}
        for p in sorted(self.folder_path.iterdir()):
            if p.is_file() and p.suffix.lower() in exts:
                self.image_paths.append(p)
                self.listbox.insert(tk.END, p.name)

        if not self.image_paths:
            messagebox.showinfo(
                "No images",
                "Selected folder contains no images (jpg/png/bmp/gif)."
            )
            self.add_info_label("No images in folder.")
        else:
            self.add_info_label(
                f"Loaded {len(self.image_paths)} images. "
                "Click 'Analyze all images' to process them."
            )
            # afișăm panouri fără analiză încă
            for img_path in self.image_paths:
                self.add_image_panel(img_path, result=None)

    def analyze_all(self):
        if not self.image_paths:
            messagebox.showwarning("No images", "Please select a folder with images first.")
            return

        self.results.clear()
        self.clear_gallery()

        for img_path in self.image_paths:
            img_str = str(img_path)
            try:
                result = DeepFace.analyze(
                    img_path=img_str,
                    actions=['age', 'gender', 'emotion', 'race']
                )

                if isinstance(result, list):
                    result = result[0]

                self.results[img_str] = result
                self.add_image_panel(img_path, result=result)
                self.root.update_idletasks()  # UI mai fluid
            except Exception as e:
                self.results[img_str] = {"error": str(e)}
                self.add_image_panel(img_path, result={"error": str(e)})

        messagebox.showinfo("Done", "Batch analysis finished.")

    def verify_selected(self):
        """Verifică dacă cele 2 imagini selectate în listbox sunt aceeași persoană."""
        sel = self.listbox.curselection()
        if len(sel) != 2:
            messagebox.showwarning(
                "Selection error",
                "Please select exactly 2 images from the list (Ctrl+Click)."
            )
            return

        img1 = self.image_paths[sel[0]]
        img2 = self.image_paths[sel[1]]

        try:
            result = DeepFace.verify(str(img1), str(img2))
            pretty = json.dumps(result, indent=2, ensure_ascii=False, default=make_json_serializable)
            messagebox.showinfo(
                "Verification result",
                f"Image 1: {img1.name}\nImage 2: {img2.name}\n\n{pretty}"
            )
        except Exception as e:
            messagebox.showerror("Error during verification", str(e))

    def save_results(self):
        if not self.results:
            messagebox.showwarning(
                "No results",
                "No analysis results to save. Run 'Analyze all images' first."
            )
            return

        save_path = filedialog.asksaveasfilename(
            title="Save results as JSON",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json")]
        )
        if not save_path:
            return

        try:
            with open(save_path, "w", encoding="utf-8") as f:
                json.dump(self.results, f, indent=2,
                          ensure_ascii=False, default=make_json_serializable)
            messagebox.showinfo("Saved", f"Results saved to:\n{save_path}")
        except Exception as e:
            messagebox.showerror("Error saving file", str(e))


if __name__ == "__main__":
    root = tk.Tk()
    app = DeepFaceGalleryApp(root)
    root.mainloop()
