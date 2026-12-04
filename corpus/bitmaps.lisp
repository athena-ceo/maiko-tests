(DEFINE-FILE-INFO :PACKAGE "XCL-USER" :READTABLE "XCL" :BASE 10)
;; Copyright (c) 2026 Athena Decision Systems SAS. MIT License (see LICENSE).
;; Bitmaps: BITBLT with each operation and source type, textures, lines and text drawn into
;; an offscreen bitmap.  Each bitmap is printed as a hash of every row, so a single pixel
;; that differs shows.

(defun show (label value) (format t "~A: ~S~%" label value))

(defun row-hashes (bm)
  (let ((w (il:bitmapwidth bm)) rows)
    (dotimes (y (il:bitmapheight bm) (nreverse rows))
      (let ((h 0)) (dotimes (x w) (setq h (mod (+ (* h 2) (il:bitmapbit bm x y)) 1000000007)))
        (push h rows)))))

(defun pattern (w h)
  (let ((bm (il:bitmapcreate w h)))
    (dotimes (y h bm) (dotimes (x w) (when (zerop (mod (+ (* x x) (* 3 y)) 7)) (il:bitmapbit bm x y 1))))))

(compile 'row-hashes) (compile 'pattern)

(defparameter *src* (pattern 61 23))
(show 'source (row-hashes *src*))
(dolist (op '(il:replace il:paint il:invert il:erase))
  (dolist (stype '(il:input il:invert))
    (dolist (place '((0 0) (5 3) (17 11) (33 1)))
      (let ((dest (pattern 77 40)))
        (il:bitblt *src* 3 2 dest (first place) (second place) 50 19 stype op)
        (show (list op stype place) (row-hashes dest))))))
(let ((dest (il:bitmapcreate 64 32)))
  (dolist (shade '(0 65535 21845 43690 4369 33825))
    (il:bltshade shade dest 3 1 50 25 'il:invert))
  (show 'textures (row-hashes dest)))
(let* ((bm (il:bitmapcreate 100 60)) (s (il:dspcreate bm)))
  (dolist (line '((0 0 99 59) (0 59 99 0) (10 5 90 5) (50 0 50 59) (3 7 97 51) (20 40 80 13)))
    (il:drawline (first line) (second line) (third line) (fourth line) 1 'il:invert s))
  (il:moveto 5 20 s)
  (il:prin1 "Medley 1986" s)
  (show 'drawn (row-hashes bm)))
(let ((bm (pattern 40 30)))
  (show 'copied (equal (row-hashes bm) (row-hashes (il:bitmapcopy bm))))
  (show 'rotated (row-hashes (il:rotate-bitmap bm)))
  (show 'expanded (row-hashes (il:expandbitmap bm 2 3))))
IL:STOP
