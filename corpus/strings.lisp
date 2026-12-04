(DEFINE-FILE-INFO :PACKAGE "XCL-USER" :READTABLE "XCL" :BASE 10)
;; Copyright (c) 2026 Athena Decision Systems SAS. MIT License (see LICENSE).
;; Characters and strings, thin (8-bit) and fat (16-bit), and what FORMAT and the printer
;; and reader make of them.

(defun show (label value) (format t "~A: ~S~%" label value))

(defparameter *s* "The Quick Brown Fox, 1986.")
(defparameter *fat* (let ((s (make-string 6 :initial-element #\a)))
                      (setf (char s 1) (code-char 233) (char s 3) (code-char 9000)
                            (char s 5) (code-char 65000))
                      s))

(defun strings ()
  (show 'basic (list (length *s*) (string-upcase *s*) (string-downcase *s*) (reverse *s*)
                     (subseq *s* 4 9) (search "Brown" *s*) (position #\, *s*)
                     (string< "abc" "abd") (string-equal "ABC" "abc") (string= "a" "b")
                     (concatenate 'string *s* "/" *s*) (string-trim " .T" *s*)
                     (count #\o *s*) (substitute #\_ #\Space *s*)))
  (show 'fat (list (length *fat*) (map 'list #'char-code *fat*) (char-code (char *fat* 3))
                   (concatenate 'string *fat* *s*) (reverse *fat*) (position (code-char 9000) *fat*)
                   (string= *fat* (copy-seq *fat*)) (subseq *fat* 2 5)))
  (show 'chars (mapcar #'(lambda (c) (list (char-code c) (char-upcase c) (char-downcase c)
                                           (alpha-char-p c) (digit-char-p c) (upper-case-p c)))
                       (coerce "aZ09 !~" 'list)))
  (show 'codes (let (l) (dotimes (i 128 (nreverse l)) (push (char-upcase (code-char i)) l)))))

(strings)
(compile 'strings)
(format t "~&-- compiled --~%")
(strings)

(dolist (x (list 0 7 -42 255 1986 123456789 (expt 2 40)))
  (show (list 'format x) (format nil "~D|~5D|~5,'0D|~B|~O|~X|~R|~:R|~@R|~:D" x x x x x x x x (min (max x 1) 3999) x)))
(show 'format-misc (format nil "~A ~S ~10A| ~10@A| ~{~A~^, ~} ~:[no~;yes~] ~@(hello world~) ~(LOUD~) ~%end"
                           "str" "str" "pad" "pad" '(1 2 3) t))
(show 'print-symbols (mapcar #'prin1-to-string '(abc |lower| |with space| nil t :key il:car il:cons)))
(show 'print-strings (mapcar #'prin1-to-string (list "plain" "quote\"d" "back\slash" *fat*)))
(show 'read-back (mapcar #'(lambda (s) (let ((x (read-from-string s)))   ; a vector prints with its address
                                         (if (and (vectorp x) (not (stringp x))) (list :vector (coerce x 'list)) x)))
                         '("(1 2 . 3)" "#(1 2 3)" "\"str\"" "#\\a" "1/3" "-1.5e3" "|Mixed Case|" "#x1F" "#b101")))
(show 'round-trip (let ((objects (list 1 -1/3 2.5 "s" #\a '(a (b . c)))))
                    (every #'equalp objects (mapcar #'(lambda (o) (read-from-string (prin1-to-string o))) objects))))
(show 'interlisp (list (il:concat "a" 1 'b) (il:mkatom "XYZ") (il:pack '(a b 1)) (il:unpack 'hello)
                       (il:nchars "hello") (il:substring "hello world" 3 7) (il:strpos "lo" "hello")
                       (il:u-case "mixed") (il:l-case "MIXED" t) (il:chcon "AB") (il:character 65)))
IL:STOP
