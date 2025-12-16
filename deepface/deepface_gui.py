import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
from pathlib import Path
import json

from deepface import DeepFace


def make_json_serializable(obj):
    """
    Funcție ajutătoare pentru json.dumps.
    Transformă tipuri precum numpy.float32 / numpy.ndarray în string,
    ca să nu mai dea eroare "Object of type float32 is not JSON serializable".
    """
    try:
        # numpy scalar -> python scalar
        if hasattr(obj, "item"):
            return obj.item()
    except Exception:
        pass
    # orice altceva necunoscut -> string
    return str(obj)


class DeepFaceApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("DeepFace Demo GUI")

        # Variabile pentru căile imaginilor
        self.img1_path: Path | None = None
        self.img2_path: Path | None = None

        # ---------- Layout ----------

        # Rând 1: buton + label pentru Imaginea 1
        frame1 = tk.Frame(root)
        frame1.pack(padx=10, pady=5, fill="x")

        tk.Button(frame1, text="Select Image 1",
                  command=self.select_img1).pack(side="left")

        self.label_img1 = tk.Label(frame1, text="No image selected", anchor="w")
        self.label_img1.pack(side="left", padx=10, fill="x", expand=True)

        # Rând 2: buton + label pentru Imaginea 2
        frame2 = tk.Frame(root)
        frame2.pack(padx=10, pady=5, fill="x")

        tk.Button(frame2, text="Select Image 2",
                  command=self.select_img2).pack(side="left")

        self.label_img2 = tk.Label(frame2, text="No image selected", anchor="w")
        self.label_img2.pack(side="left", padx=10, fill="x", expand=True)

        # Rând 3: butoane de acțiune
        frame_buttons = tk.Frame(root)
        frame_buttons.pack(padx=10, pady=5, fill="x")

        tk.Button(frame_buttons, text="Analyze Image 1",
                  command=self.analyze_img1).pack(side="left", padx=5)

        tk.Button(frame_buttons, text="Verify Images",
                  command=self.verify_images).pack(side="left", padx=5)

        # Zonă text pentru rezultate
        self.text_output = scrolledtext.ScrolledText(root, height=20, width=80)
        self.text_output.pack(padx=10, pady=10, fill="both", expand=True)

        self.log("DeepFace GUI ready.\nSelect images and run analysis.")

    # ---------- Funcții ajutătoare ----------

    def log(self, msg: str):
        """Scrie mesaje în zona de text."""
        self.text_output.insert(tk.END, msg + "\n")
        self.text_output.see(tk.END)

    def select_img1(self):
        file_path = filedialog.askopenfilename(
            title="Select Image 1",
            filetypes=[("Images", "*.jpg *.jpeg *.png *.bmp *.gif"), ("All files", "*.*")]
        )
        if file_path:
            self.img1_path = Path(file_path)
            self.label_img1.config(text=str(self.img1_path))
            self.log(f"Selected Image 1: {self.img1_path}")

    def select_img2(self):
        file_path = filedialog.askopenfilename(
            title="Select Image 2",
            filetypes=[("Images", "*.jpg *.jpeg *.png *.bmp *.gif"), ("All files", "*.*")]
        )
        if file_path:
            self.img2_path = Path(file_path)
            self.label_img2.config(text=str(self.img2_path))
            self.log(f"Selected Image 2: {self.img2_path}")

    def analyze_img1(self):
        if self.img1_path is None:
            messagebox.showwarning("No image", "Please select Image 1 first.")
            return

        self.log("\n[Analyze] Starting analysis for Image 1...")
        try:
            result = DeepFace.analyze(
                img_path=str(self.img1_path),
                actions=['age', 'gender', 'emotion', 'race']
            )

            # Unele versiuni de DeepFace întorc listă, altele dict
            if isinstance(result, list):
                result = result[0]

            pretty = json.dumps(
                result,
                indent=2,
                ensure_ascii=False,
                default=make_json_serializable
            )
            self.log("Analysis result:\n" + pretty)

        except Exception as e:
            messagebox.showerror("Error during analysis", str(e))
            self.log(f"Error: {e}")

    def verify_images(self):
        if self.img1_path is None or self.img2_path is None:
            messagebox.showwarning(
                "Images missing",
                "Please select both Image 1 and Image 2."
            )
            return

        self.log("\n[Verify] Comparing Image 1 and Image 2...")
        try:
            result = DeepFace.verify(
                img1_path=str(self.img1_path),
                img2_path=str(self.img2_path)
            )

            pretty = json.dumps(
                result,
                indent=2,
                ensure_ascii=False,
                default=make_json_serializable
            )
            self.log("Verification result:\n" + pretty)

        except Exception as e:
            messagebox.showerror("Error during verification", str(e))
            self.log(f"Error: {e}")


if __name__ == "__main__":
    root = tk.Tk()
    app = DeepFaceApp(root)
    root.mainloop()
