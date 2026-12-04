(DEFINE-FILE-INFO :PACKAGE "XCL-USER" :READTABLE "XCL" :BASE 10)
;; Copyright (c) 2026 Athena Decision Systems SAS. MIT License (see LICENSE).
;; Integers across Medley's three representations: small (17 bits), FIXP (32 bits) and
;; bignums, and the boundaries between them, interpreted and compiled.

(defun show (label value) (format t "~A: ~S~%" label value))

(defparameter *edges*
  '(0 1 -1 65535 65536 -65536 -65537 32767 32768 -32768 -32769
    2147483647 2147483648 -2147483648 -2147483649 4294967295 4294967296))

(defun arith (a b)
  (list (+ a b) (- a b) (* a b)
        (if (zerop b) :zero (multiple-value-list (floor a b)))
        (if (zerop b) :zero (multiple-value-list (truncate a b)))
        (if (zerop b) :zero (multiple-value-list (ceiling a b)))
        (if (zerop b) :zero (multiple-value-list (round a b)))
        (if (zerop b) :zero (mod a b))
        (if (zerop b) :zero (rem a b))
        (gcd a b) (max a b) (min a b) (< a b) (= a b)))

(defun bits (a)
  (list (ash a 1) (ash a -1) (ash a 17) (ash a -17) (lognot a)
        (logand a 65535) (logior a 1) (logxor a -1) (integer-length a)
        (logcount (abs a)) (evenp a) (minusp a)))

(defun all-pairs ()
  (dolist (a *edges*)
    (show (list 'bits a) (bits a))
    (dolist (b '(1 -1 3 -7 65536 2147483648))
      (show (list a b) (arith a b)))))

(all-pairs)
(compile 'arith)
(compile 'bits)
(format t "~&-- compiled --~%")
(all-pairs)

;; Interlisp's own integer arithmetic.
(dolist (a '(65535 2147483647 -2147483648 12345))
  (show (list 'il a)
        (list (il:iplus a 1) (il:idifference a 1) (il:itimes a 3)
              (il:iquotient a 7) (il:iremainder a 7) (il:llsh 1 20) (il:lrsh a 3)
              (il:logand a 255) (il:imax a 0) (il:imin a 0))))

;; Powers, factorials, printing in other bases.
(dotimes (n 70) (show (list 'expt 2 n) (expt 2 n)))
(show '(expt 3 200) (expt 3 200))
(let ((f 1)) (dotimes (i 60) (setq f (* f (1+ i))) (show (list 'factorial (1+ i)) f)))
(dolist (base '(2 8 16 36))
  (let ((*print-base* base) (*print-radix* t))
    (show (list 'base base) (list 0 255 -255 65536 2147483648 (expt 10 30)))))
(dolist (s '("0" "-12345" "2147483648" "123456789012345678901234567890"))
  (show (list 'parse s) (parse-integer s)))
(show 'isqrt (mapcar #'isqrt '(0 1 2 99 100 65536 2147483647 4294967296)))
IL:STOP
