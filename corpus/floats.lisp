(DEFINE-FILE-INFO :PACKAGE "XCL-USER" :READTABLE "XCL" :BASE 10)
;; Copyright (c) 2026 Athena Decision Systems SAS. MIT License (see LICENSE).
;; Single floats: arithmetic, comparison, conversion, printing and the transcendental
;; functions, interpreted and compiled.  Medley's floats are IEEE single precision.

(defun show (label value) (format t "~A: ~S~%" label value))

;; An operation that overflows signals an error in Medley: its type is printed instead.
(defmacro try (form) `(handler-case ,form (error (c) (list :error (type-of c)))))

(defparameter *values*
  '(0.0 1.0 -1.0 0.5 0.1 3.0 1.0e10 -2.5e-5 3.4028235e38 1.1754944e-38 123456.78 1.0e-7))

(defun arith (a b)
  (list (try (+ a b)) (try (- a b)) (try (* a b)) (if (zerop b) :zero (try (/ a b)))
        (< a b) (= a b) (max a b) (min a b)))

(defun conv (a)
  (list (truncate a) (floor a) (ceiling a) (round a) (fround a) (abs a) (- a)
        (float-sign a) (multiple-value-list (decode-float (if (zerop a) 1.0 a)))
        (multiple-value-list (integer-decode-float (if (zerop a) 1.0 a)))
        (rational (if (> (abs a) 1.0e9) 1.5 a))))

(defun run-all ()
  (dolist (a *values*)
    (show (list 'conv a) (conv a))
    (dolist (b '(1.0 -3.0 0.1 7.5e3 1.0e-20))
      (show (list a b) (arith a b)))))

(run-all)
(compile 'arith)
(compile 'conv)
(format t "~&-- compiled --~%")
(run-all)

;; Mixed integer, ratio and float arithmetic.
(dolist (x '(1 -7 65536 2147483648 1/3 -5/7))
  (show (list 'mixed x) (list (+ x 0.5) (* x 2.0) (/ x 4.0) (float x) (< x 0.25))))

;; Square roots and transcendental functions over a range.
(defun transcendental (x)
  (list (sqrt (abs x)) (sin x) (cos x) (tan x) (atan x) (atan x 2.0)
        (try (exp (min x 80.0))) (if (> x 0.0) (log x) :none) (expt (abs x) 1.5)
        (try (sinh (min x 80.0))) (try (cosh (min x 80.0))) (tanh x)))

(dotimes (i 41)
  (let ((x (* (- i 20) 0.37)))
    (show (list 'f x) (transcendental x))))
(compile 'transcendental)
(dotimes (i 41)
  (let ((x (* (- i 20) 0.37)))
    (show (list 'compiled-f x) (transcendental x))))

;; Interlisp's float arithmetic and the conversions it does on its own.
(dolist (a '(1.5 -2.25 1.0e30 3))
  (show (list 'il a)
        (list (il:fplus a 1) (il:fdifference a 1) (try (il:ftimes a 3)) (il:fquotient a 7)
              (il:plus a 1) (il:times a 0.5) (il:fix a) (il:fixr a) (il:float a))))

;; Printing.
(dolist (x '(1.0 10.0 100.0 1.0e6 1.0e7 1.234567e-3 1.0e-10 -0.0 0.33333334))
  (show (list 'print x) (list (prin1-to-string x) (format nil "~F ~E ~G ~,3F ~10,2E" x x x x x))))
IL:STOP
