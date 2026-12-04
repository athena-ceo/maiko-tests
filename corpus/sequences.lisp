(DEFINE-FILE-INFO :PACKAGE "XCL-USER" :READTABLE "XCL" :BASE 10)
;; Copyright (c) 2026 Athena Decision Systems SAS. MIT License (see LICENSE).
;; Lists, vectors, arrays of every element type, sorting and hash tables.

(defun show (label value) (format t "~A: ~S~%" label value))

(defun lcg (seed n) (let (l) (dotimes (i n (nreverse l)) (setq seed (mod (+ (* seed 1103515245) 12345) 2147483648)) (push (mod seed 1000) l))))

(defun lists ()
  (let ((l (lcg 42 40)))
    (show 'list l)
    (show 'sorted (sort (copy-list l) #'<))
    (show 'stable (stable-sort (mapcar #'(lambda (x) (cons (mod x 10) x)) l) #'< :key #'car))
    (show 'ops (list (length l) (reverse l) (remove-duplicates l) (reduce #'+ l) (reduce #'max l)
                     (mapcar #'1+ (subseq l 0 5)) (member 500 l) (position 7 l) (count-if #'evenp l)
                     (remove-if #'oddp l) (last l 3) (butlast l 35) (nthcdr 37 l) (append '(a) l '(z))
                     (assoc 3 '((1 . a) (3 . c))) (union '(1 2 3) '(3 4)) (intersection '(1 2 3) '(2 3 4))
                     (set-difference '(1 2 3 4) '(2 4)) (subst 'x 1 '(1 (1 2) 3)) (mapcan #'list '(1 2) '(3 4))
                     (every #'numberp l) (some #'zerop l) (equal l (copy-tree l))))))

(defun arrays ()
  (dolist (type '(bit (unsigned-byte 8) (unsigned-byte 16) (signed-byte 32) single-float string-char t))
    (let ((a (make-array 20 :element-type type)))
      (dotimes (i 20)
        (setf (aref a i) (cond ((eq type 'bit) (mod i 2)) ((equal type '(unsigned-byte 8)) (* i 13))
                               ((equal type '(unsigned-byte 16)) (* i 3001)) ((equal type '(signed-byte 32)) (* (- i 10) 100000007))
                               ((eq type 'single-float) (/ i 3.0)) ((eq type 'string-char) (code-char (+ 65 i)))
                               (t (list i)))))
      (show (list 'array type) (list (coerce a 'list) (array-element-type a) (length a) (aref a 19)))))
  (let ((m (make-array '(3 4 5) :initial-element 0)))
    (dotimes (i 3) (dotimes (j 4) (dotimes (k 5) (setf (aref m i j k) (+ (* 100 i) (* 10 j) k)))))
    (show 'multi (list (aref m 2 3 4) (array-dimensions m) (array-total-size m) (array-row-major-index m 1 2 3))))
  (let ((v (make-array 4 :adjustable t :fill-pointer 0)))
    (dotimes (i 100) (vector-push-extend (* i i) v))
    (show 'adjustable (list (length v) (aref v 99) (fill-pointer v) (coerce (subseq v 95) 'list))))
  (let ((b1 (make-array 70 :element-type 'bit :initial-element 0)) (b2 (make-array 70 :element-type 'bit :initial-element 1)))
    (dotimes (i 70) (when (zerop (mod i 3)) (setf (sbit b1 i) 1)))
    (show 'bits (list (mapcar #'(lambda (b) (coerce b 'list)) (list b1 (bit-and b1 b2) (bit-xor b1 b2) (bit-not b1)))
                      (count 1 b1)))))
;; Arrays print with their address (#<ARRAY … @ 770,270>), which differs from run to run:
;; they are shown as lists.

(defun hashes ()
  (dolist (test (list #'eq #'eql #'equal))
    (let ((h (make-hash-table :test test)) keys)
      (dotimes (i 500) (setf (gethash (if (eq test #'equal) (format nil "k~D" i) i) h) (* i 7)))
      (dotimes (i 100) (remhash (if (eq test #'equal) (format nil "k~D" (* 5 i)) (* 5 i)) h))
      (maphash #'(lambda (k v) (push (list k v) keys)) h)
      (show (list 'hash (hash-table-count h))
            (subseq (sort keys #'string< :key #'(lambda (e) (princ-to-string (car e)))) 0 12)))))

(lists) (arrays) (hashes)
(compile 'lists) (compile 'arrays) (compile 'hashes)
(format t "~&-- compiled --~%")
(lists) (arrays) (hashes)
IL:STOP
