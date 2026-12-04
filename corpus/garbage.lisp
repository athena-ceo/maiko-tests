(DEFINE-FILE-INFO :PACKAGE "XCL-USER" :READTABLE "XCL" :BASE 10)
;; Copyright (c) 2026 Athena Decision Systems SAS. MIT License (see LICENSE).
;; The garbage collector: a long-lived structure kept while much more is allocated and
;; dropped, through many collections; then the long-lived data is checked unchanged.

(defun show (label value) (format t "~A: ~S~%" label value))

(defun checksum (x)
  (cond ((consp x) (let ((h 1))           ; along the list without recursion: lists are long
                     (loop (setq h (mod (+ (* 31 h) (checksum (car x))) 1000000007))
                           (setq x (cdr x))
                           (unless (consp x) (return (mod (+ (* 31 h) (checksum x)) 1000000007))))))
        ((integerp x) (mod x 1000000007))
        ((stringp x) (reduce #'(lambda (a c) (mod (+ (* a 131) (char-code c)) 1000000007)) x :initial-value 7))
        ((floatp x) (checksum (truncate (* x 1000))))
        ((symbolp x) (checksum (symbol-name x)))
        ((vectorp x) (checksum (coerce x 'list)))
        (t 1)))

(defun build (n seed)
  (let (l) (dotimes (i n l)
             (push (list (+ i seed) (format nil "s~D" (* i seed)) (* 0.5 i)
                         (make-array 3 :initial-element i) (cons i (- i)))
                   l))))

(defun churn (rounds size)
  (let ((total 0))
    (dotimes (r rounds total)
      (let ((garbage (build size r)))
        (setq total (mod (+ total (checksum garbage)) 1000000007))
        (setq garbage (make-string 2000 :initial-element #\x))
        (setq garbage (make-array 5000))
        (setq garbage nil)))))

(compile 'checksum) (compile 'build) (compile 'churn)

(defparameter *kept* (build 3000 17))
(defparameter *kept-hash* (make-hash-table :test #'equal))
(dotimes (i 2000) (setf (gethash (format nil "key~D" i) *kept-hash*) (list i (* i i))))
(defparameter *before* (checksum *kept*))
(show 'kept-checksum *before*)
(show 'churn (churn 60 2000))
(show 'kept-unchanged (= *before* (checksum *kept*)))
(show 'hash-intact
      (let ((ok t)) (dotimes (i 2000 ok)
                      (unless (equal (gethash (format nil "key~D" i) *kept-hash*) (list i (* i i)))
                        (setq ok nil)))))
(show 'hash-count (hash-table-count *kept-hash*))
(il:reclaim)
(show 'after-reclaim (list (= *before* (checksum *kept*)) (length *kept*)))
(show 'circular (let ((c (list 1 2 3))) (setf (cdr (last c)) c) (list (nth 100 c) (eq c (nthcdr 3 c)))))
IL:STOP
