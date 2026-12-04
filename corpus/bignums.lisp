(DEFINE-FILE-INFO :PACKAGE "XCL-USER" :READTABLE "XCL" :BASE 10)
;; Copyright (c) 2026 Athena Decision Systems SAS. MIT License (see LICENSE).
;; Bignums and ratios: long arithmetic, division, gcd, and exact rational arithmetic.
;; (Interpreted code takes much more stack than compiled: deep recursion is compiled first.)

(defun show (label value) (format t "~A: ~S~%" label value))

(defun fib (n) (let ((a 0) (b 1)) (dotimes (i n a) (psetq a b b (+ a b)))))
(defun fact (n) (if (< n 2) 1 (* n (fact (1- n)))))

(dolist (n '(50 100 200 300)) (show (list 'fib n) (fib n)))
(show '(fact 30) (fact 30))
(compile 'fact)
(show '(compiled fact 150) (fact 150))

(let ((a (fact 60)) (b (+ (expt 2 100) 12345)))
  (show 'big+ (+ a b)) (show 'big- (- b a)) (show 'big* (* a b))
  (show 'big-floor (multiple-value-list (floor a b)))
  (show 'big-truncate-neg (multiple-value-list (truncate (- a) b)))
  (show 'big-gcd (gcd a (* b 6)))
  (show 'big-mod (mod (- a) 1000000007))
  (show 'big-ash (list (ash a -40) (ash a 7) (logand a (1- (expt 2 64))) (integer-length a)))
  (show 'big-compare (list (< a b) (= a a) (> (- a) b)))
  (show 'big-float (list (float (/ b (expt 10 20))) (float (/ (fact 25) b)))))

(dolist (r '(1/3 -2/7 22/7 355/113 1/65536 65537/3))
  (show (list 'ratio r)
        (list (+ r 1/6) (* r r) (/ r 3) (- r 1) (numerator r) (denominator r)
              (floor r) (round r) (float r) (< r 1/2))))

(let ((sum 0)) (dotimes (i 200) (setq sum (+ sum (/ 1 (1+ i))))) (show 'harmonic-200 sum))
(show 'pi-digits
      (let* ((digits 120) (unity (expt 10 (+ digits 10))))
        (labels ((arctan-inv (x)
                   (let ((sum 0) (term (floor unity x)) (n 1) (sign 1) (x2 (* x x)))
                     (loop (when (zerop term) (return sum))
                           (setq sum (+ sum (* sign (floor term n))))
                           (setq term (floor term x2) n (+ n 2) sign (- sign))))))
          (floor (* 4 (- (* 4 (arctan-inv 5)) (arctan-inv 239))) (expt 10 10)))))
IL:STOP
