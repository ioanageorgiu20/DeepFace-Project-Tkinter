from pathlib import Path
from deepface import DeepFace

print("=== DeepFace Demo ===\n")

# 0. Stabilim calea către directorul principal al proiectului DeepFace
ROOT_DIR = Path(__file__).resolve().parent.parent

# Căi către imaginile de test din repo
img1 = ROOT_DIR / "tests" / "dataset" / "img32.jpg"
img2 = ROOT_DIR / "tests" / "dataset" / "img1.jpg"

print("Using image 1:", img1)
print("Using image 2:", img2, "\n")

# 1. Test import
print("[1] Import DeepFace: OK\n")

# 2. ANALYZE
print("[2] Analyzing img1 (age, gender, emotion, race)...")
analysis = DeepFace.analyze(
    img_path=str(img1),
    actions=['age', 'gender', 'emotion', 'race']
)
print("Analysis Result:")
print(analysis, "\n")

# 3. VERIFY
print("[3] Verifying if img1 and img2 are of the same person...")
verification = DeepFace.verify(
    img1_path=str(img1),
    img2_path=str(img2)
)
print("Verification Result:")
print(verification, "\n")

# 4. REPRESENT (embedding)
print("[4] Extracting facial embedding for img1...")
embedding = DeepFace.represent(img_path=str(img1))
print("Embedding vector length:", len(embedding[0]["embedding"]))
print("First 5 values:", embedding[0]["embedding"][:5], "\n")

# 5. FACE DETECTION
print("[5] Detecting faces in img1...")
faces = DeepFace.extract_faces(img_path=str(img1))
print(f"Detected {len(faces)} face(s).\n")

print("=== DONE! DeepFace Demo executed successfully ===")
