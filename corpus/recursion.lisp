(DEFINE-FILE-INFO :PACKAGE "XCL-USER" :READTABLE "XCL" :BASE 10)
;; Copyright (c) 2026 Athena Decision Systems SAS. MIT License (see LICENSE).
;; The stack: deep recursion, mutual recursion, non-local exits through many frames, and
;; special variables bound at depth, interpreted and compiled.

(defun show (label value) (format t "~A: ~S~%" label value))

(defun depth (n) (if (zerop n) 0 (1+ (depth (1- n)))))
(defun tak (x y z) (if (not (< y x)) z (tak (tak (1- x) y z) (tak (1- y) z x) (tak (1- z) x y))))
(defun ack (m n) (cond ((zerop m) (1+ n)) ((zerop n) (ack (1- m) 1)) (t (ack (1- m) (ack m (1- n))))))
(defun fib (n) (if (< n 2) n (+ (fib (1- n)) (fib (- n 2)))))
(defun my-even (n) (if (zerop n) t (my-odd (1- n))))
(defun my-odd (n) (if (zerop n) nil (my-even (1- n))))
(defun many-args (a b c d e f g h i j) (list j i h g f e d c b a))
(defun sum-rest (&rest xs) (if xs (+ (car xs) (apply #'sum-rest (cdr xs))) 0))

(defvar *level* 0)
(defun special-depth (n) (let ((*level* (1+ *level*))) (if (zerop n) *level* (special-depth (1- n)))))
(defun throw-from (n) (if (zerop n) (throw 'out :thrown) (list (throw-from (1- n)))))
(defun unwind-count (n log)
  (if (zerop n) (throw 'done log)
      (unwind-protect (unwind-count (1- n) log) (push n (car log)))))

(defun run-all (n)
  (show 'depth (list (depth 10) (depth n)))
  (show 'tak (tak 18 12 6))
  (show 'ack (list (ack 2 3) (if (> n 100) (ack 3 3) :deep)))
  (show 'fib (mapcar #'fib '(0 1 2 10 18)))
  (show 'mutual (list (my-even n) (my-odd (1+ n)) (my-even (1+ n))))
  (show 'many-args (many-args 1 2 3 4 5 6 7 8 9 10))
  (show 'sum-rest (sum-rest 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20))
  (show 'apply-100 (apply #'+ (let (l) (dotimes (i 100 l) (push i l)))))
  (show 'special-depth (list (special-depth n) *level*))
  (show 'throw (catch 'out (throw-from n)))
  (show 'unwind (let ((log (list nil))) (catch 'done (unwind-count (min n 50) log)) (length (car log)))))

;; Interpreted code takes far more stack per call than compiled code: on Medley 260810 an
;; interpreted recursion overflows the stack between 100 and 150 deep, a compiled one between
;; 2000 and 3000.  The interpreted run stays shallow; the compiled one goes deeper.
(run-all 40)
(dolist (f '(depth tak ack fib my-even my-odd many-args sum-rest special-depth throw-from unwind-count))
  (compile f))
(format t "~&-- compiled --~%")
(run-all 40)
(run-all 1000)
(show 'compiled-deeper (list (depth 1500) (fib 22) (special-depth 1000)))
IL:STOP
