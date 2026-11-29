"""Membuat presentation/presentasi.pptx (lalu PDF via LibreOffice)."""
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
import os
R=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'results')+'/'
prs=Presentation(); prs.slide_width=Inches(13.333); prs.slide_height=Inches(7.5)
blank=prs.slide_layouts[6]
NAVY=RGBColor(0x1d,0x3d,0x6e)
def slide(title, bullets=None, img=None, img_left=None, img_w=None, top=1.25, fs=20):
    s=prs.slides.add_slide(blank)
    tb=s.shapes.add_textbox(Inches(0.5),Inches(0.3),Inches(12.3),Inches(0.9)).text_frame
    tb.text=title; p=tb.paragraphs[0]; p.font.size=Pt(32); p.font.bold=True; p.font.color.rgb=NAVY
    if bullets:
        w = 12.3 if (not img or img_left is not None) else (12.3-(img_w or 6.5)-0.3)
        tf=s.shapes.add_textbox(Inches(0.5),Inches(top),Inches(w),Inches(5.8)).text_frame; tf.word_wrap=True
        for i,b in enumerate(bullets):
            p=tf.paragraphs[0] if i==0 else tf.add_paragraph()
            lvl=1 if b.startswith('  ') else 0
            p.text=('• ' if lvl==0 else '– ')+b.strip(); p.level=lvl
            p.font.size=Pt(fs if lvl==0 else fs-3); p.space_after=Pt(6)
    if img:
        iw=img_w or 6.5
        left = img_left if img_left is not None else (13.333-iw-0.4 if bullets else (13.333-iw)/2)
        s.shapes.add_picture(img,Inches(left),Inches(top),width=Inches(iw))
    return s
def table(s, rows, top, colw, fs=13):
    t=s.shapes.add_table(len(rows),len(rows[0]),Inches(0.5),Inches(top),Inches(sum(colw)),Inches(0.35*len(rows))).table
    for j,w in enumerate(colw): t.columns[j].width=Inches(w)
    for i,r in enumerate(rows):
        for j,v in enumerate(r):
            c=t.cell(i,j); c.text=str(v)
            for p in c.text_frame.paragraphs: p.font.size=Pt(fs); p.font.bold=(i==0)

s=slide("P02 — Motion Detection & Object Tracking",["Final Project Computer Vision — Universitas Pendidikan Indonesia","2402756 / Aulia Aufa Zahron","2402730 / Kaylla Asyifa","2402905 / Muhammad Nur Kahfi","2400867 / Reifana Muhamad Al Kindi","Python · OpenCV · NumPy · Matplotlib"],top=2.2,fs=22)
slide("Masalah & Tujuan",["Menemukan orang yang bergerak pada video kamera statis dan melacak lintasannya",
 "Tahapan: ekstraksi frame → deteksi gerakan → bounding box → tracking → lintasan & kecepatan (px/s)",
 "Eksperimen wajib:","  Frame Differencing vs MOG2","  Dua konfigurasi tracking: Centroid vs Centroid + Lucas-Kanade","  Uji kecepatan, pencahayaan, occlusion (+ arah, objek diam, multi-objek)",
 "Batasan: kamera statis, indoor, kecepatan dalam pixel/detik @640×360 (tanpa kalibrasi metrik)"])
s=slide("Dataset: 10 video rekaman sendiri",None)
table(s,[["Video","Skenario","Aspek"],["v01","jalan santai kiri→kanan","Baseline"],["v02","jalan cepat","Kecepatan"],["v03","lari","Kecepatan tinggi"],
 ["v04","putar balik","Perubahan arah"],["v05","berhenti ±3 s","Objek diam"],["v06","2 orang berpapasan","Multi-objek"],["v07","2 orang beriringan","Objek menempel"],
 ["v08","lewat di belakang tiang","Occlusion"],["v09","lampu redup","Cahaya rendah"],["v10","lampu dimatikan/dinyalakan","Perubahan cahaya"]],1.3,[1.2,5,3.5],fs=15)
s.shapes.add_textbox(Inches(10.4),Inches(1.4),Inches(2.7),Inches(4)).text_frame.text="2.591 frame\n30 fps\nGT: 1.978 bbox\n(semi-otomatis +\nkeyframe manual,\ndiverifikasi visual)"
slide("Pipeline",["Resize 640×360, ROI = area dinding (x < 544 px)","Mask → opening 3×3 → closing 25×25 → contour → bbox (luas ≥ 1.500 px)",
 "FD: |G_t − G_(t−2)| > 25","MOG2: GMM per piksel, varThreshold 32, history 300, bayangan dibuang",
 "T1: nearest centroid (≤ 90 px), hapus setelah 5 frame hilang","T2: + LK optical flow (Shi-Tomasi) memprediksi posisi, bertahan 20 frame",
 "Kecepatan v = ‖c_t − c_(t−1)‖·fps, moving average 9 frame"],img=R+'images/pipeline.png',img_w=12.3,img_left=0.5,top=1.2,fs=18)
# fix overlap: move bullets below image
sl=prs.slides[-1]; sl.shapes[1].top=Inches(3.7)
slide("Contoh: mask FD vs MOG2",["Kiri atas: frame asli","Kanan atas: mask FD (tepi, berlubang)","Kiri bawah: mask MOG2 (lebih penuh)","Kanan bawah: hasil tracking + lintasan"],img=R+'images/v10_lampu_berubah_masks.jpg',img_w=8.3)
s=slide("Hasil ringkas (10 video)",None)
table(s,[["Detektor","Tracker","Precision","Recall","F1","Pos.err (px)","Track recall","ID sw.","FPS"],
 ["FrameDiff","Centroid","0,857","0,868","0,862","15,2","0,863","3,8","414"],["FrameDiff","Centroid+LK","0,857","0,868","0,862","15,6","0,891","3,5","202"],
 ["MOG2","Centroid","0,840","0,891","0,865","18,3","0,870","1,3","204"],["MOG2","Centroid+LK","0,840","0,891","0,865","19,3","0,914","1,9","135"]],1.3,[1.6,1.7,1.3,1.2,1.1,1.5,1.5,1.1,1.0],fs=15)
s.shapes.add_picture(R+'plots/summary_detection.png',Inches(0.5),Inches(3.4),width=Inches(12.3))
slide("FD vs MOG2: kapan unggul?",["FD unggul saat objek terus bergerak & cahaya baik","  v01 F1 0,98 vs 0,93 (MOG2 terganggu auto-exposure kamera)","  v04 0,95 vs 0,89 (ghost MOG2 saat berbalik)",
 "MOG2 unggul saat objek berhenti / cahaya redup","  v05 berhenti: 0,77 vs 0,91 (FD: objek diam tak terlihat)","  v09 redup: 0,51 vs 0,83 (noise sensor, kontras rendah)",
 "Keduanya gagal memisahkan 2 orang yang menempel (v07)"],img=R+'images/v05_berhenti_masks.jpg',img_w=6.2,fs=18)
slide("Centroid vs Centroid + LK flow",["Track recall naik: 0,863→0,891 (FD), 0,870→0,914 (MOG2)","Fragmentasi ID turun (FD 3,2→2,7 ID per video)",
 "Biaya: error posisi +0,4–1,0 px, FPS turun ±35–50%","ID switch belum tentu turun (v06 MOG2: 4→8)"],img=R+'plots/summary_tracking.png',img_w=12.3,img_left=0.5,top=3.4,fs=18)
sl=prs.slides[-1]; sl.shapes[1].top=Inches(1.2)
slide("Lintasan & kecepatan (v04 putar balik)",["Posisi-x naik → berhenti di tepi kanan (t≈5 s) → turun","Kecepatan GT 60–350 px/s","Lonjakan saat masuk/keluar frame (bbox terpotong)"],img=R+'plots/v04_bolak_balik_position_speed.png',img_w=7.2,fs=18)
slide("Analisis kegagalan",["Objek menempel (v06, v07): satu blob = dua orang → FN & ID tertukar","Occlusion (v08): penghalang ikut bergeser → FP; blob terbelah, digabung kembali",
 "Cahaya redup (v09): FD terfragmentasi, 13 ID switch","Lampu berubah (v10): 1 frame FP besar; MOG2 pulih lebih lama, ID lebih stabil",
 "GT semi-otomatis (±10 px) sedikit menguntungkan metode berbasis latar"],img=R+'plots/v06_dua_berpapasan_trajectory.png',img_w=6.0,fs=18)
slide("Kesimpulan & pengembangan",["Pipeline klasik: F1 ≈ 0,86, error posisi 15–19 px, 135–414 FPS (real-time)","FD: terbaik untuk objek terus bergerak; MOG2: objek diam & cahaya redup",
 "LK flow meningkatkan track recall & mengurangi fragmentasi ID","Pengembangan:","  Kalman + Hungarian + fitur warna (kurangi ID switch)","  Watershed / detektor orang untuk objek menempel",
 "  Kompensasi exposure sebelum MOG2, kalibrasi untuk m/s"])
slide("Demo",["demo/demo.mp4 (±2 menit): 10 skenario, tampilan 2×2","Live: python src/main.py v06_dua_berpapasan"],top=2.5,fs=24)
prs.save(os.path.join(os.path.dirname(os.path.abspath(__file__)),'presentasi.pptx'))
