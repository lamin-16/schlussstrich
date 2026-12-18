(* SPDX-License-Identifier: Apache-2.0
   Copyright (c) 2026 lamin-16 *)

(* Referenz-Pruefer in OCaml. Nutzung: pruefkette DATEI *)

let mask = 0xFFFFFFFF

let rotr x n = ((x lsr n) lor (x lsl (32 - n))) land mask

let k = [|
  0x428a2f98; 0x71374491; 0xb5c0fbcf; 0xe9b5dba5; 0x3956c25b; 0x59f111f1; 0x923f82a4; 0xab1c5ed5;
  0xd807aa98; 0x12835b01; 0x243185be; 0x550c7dc3; 0x72be5d74; 0x80deb1fe; 0x9bdc06a7; 0xc19bf174;
  0xe49b69c1; 0xefbe4786; 0x0fc19dc6; 0x240ca1cc; 0x2de92c6f; 0x4a7484aa; 0x5cb0a9dc; 0x76f988da;
  0x983e5152; 0xa831c66d; 0xb00327c8; 0xbf597fc7; 0xc6e00bf3; 0xd5a79147; 0x06ca6351; 0x14292967;
  0x27b70a85; 0x2e1b2138; 0x4d2c6dfc; 0x53380d13; 0x650a7354; 0x766a0abb; 0x81c2c92e; 0x92722c85;
  0xa2bfe8a1; 0xa81a664b; 0xc24b8b70; 0xc76c51a3; 0xd192e819; 0xd6990624; 0xf40e3585; 0x106aa070;
  0x19a4c116; 0x1e376c08; 0x2748774c; 0x34b0bcb5; 0x391c0cb3; 0x4ed8aa4a; 0x5b9cca4f; 0x682e6ff3;
  0x748f82ee; 0x78a5636f; 0x84c87814; 0x8cc70208; 0x90befffa; 0xa4506ceb; 0xbef9a3f7; 0xc67178f2
|]

let sha256_hex (msg : string) : string =
  let len = String.length msg in
  let z = ((55 - len) mod 64 + 64) mod 64 in
  let total = len + 1 + z + 8 in
  let buf = Bytes.make total '\000' in
  Bytes.blit_string msg 0 buf 0 len;
  Bytes.set buf len '\x80';
  let bits = len * 8 in
  for i = 0 to 7 do
    Bytes.set buf (total - 1 - i) (Char.chr ((bits lsr (8 * i)) land 0xff))
  done;
  let h = [|
  0x6a09e667; 0xbb67ae85; 0x3c6ef372; 0xa54ff53a; 0x510e527f; 0x9b05688c; 0x1f83d9ab; 0x5be0cd19
  |] in
  let w = Array.make 64 0 in
  for blk = 0 to (total / 64) - 1 do
    for i = 0 to 15 do
      let j = (blk * 64) + (i * 4) in
      w.(i) <-
        (Char.code (Bytes.get buf j) lsl 24)
        lor (Char.code (Bytes.get buf (j + 1)) lsl 16)
        lor (Char.code (Bytes.get buf (j + 2)) lsl 8)
        lor Char.code (Bytes.get buf (j + 3))
    done;
    for i = 16 to 63 do
      let s0 = (rotr w.(i - 15) 7) lxor (rotr w.(i - 15) 18) lxor (w.(i - 15) lsr 3) in
      let s1 = (rotr w.(i - 2) 17) lxor (rotr w.(i - 2) 19) lxor (w.(i - 2) lsr 10) in
      w.(i) <- (w.(i - 16) + s0 + w.(i - 7) + s1) land mask
    done;
    let a = ref h.(0) and b = ref h.(1) and c = ref h.(2) and d = ref h.(3) in
    let e = ref h.(4) and f = ref h.(5) and g = ref h.(6) and hh = ref h.(7) in
    for i = 0 to 63 do
      let s1 = (rotr !e 6) lxor (rotr !e 11) lxor (rotr !e 25) in
      let ch = (!e land !f) lxor (((lnot !e) land mask) land !g) in
      let t1 = (!hh + s1 + ch + k.(i) + w.(i)) land mask in
      let s0 = (rotr !a 2) lxor (rotr !a 13) lxor (rotr !a 22) in
      let maj = (!a land !b) lxor (!a land !c) lxor (!b land !c) in
      let t2 = (s0 + maj) land mask in
      hh := !g;
      g := !f;
      f := !e;
      e := (!d + t1) land mask;
      d := !c;
      c := !b;
      b := !a;
      a := (t1 + t2) land mask
    done;
    h.(0) <- (h.(0) + !a) land mask;
    h.(1) <- (h.(1) + !b) land mask;
    h.(2) <- (h.(2) + !c) land mask;
    h.(3) <- (h.(3) + !d) land mask;
    h.(4) <- (h.(4) + !e) land mask;
    h.(5) <- (h.(5) + !f) land mask;
    h.(6) <- (h.(6) + !g) land mask;
    h.(7) <- (h.(7) + !hh) land mask
  done;
  String.concat "" (List.map (Printf.sprintf "%08x") (Array.to_list h))

let lies_datei pfad =
  let ic = open_in_bin pfad in
  let n = in_channel_length ic in
  let s = really_input_string ic n in
  close_in ic;
  s

let ohne_cr z =
  let l = String.length z in
  if l > 0 && z.[l - 1] = '\r' then String.sub z 0 (l - 1) else z

let () =
  if Array.length Sys.argv <> 2 then begin
    prerr_endline "Nutzung: pruefkette DATEI";
    exit 2
  end;
  let text = lies_datei Sys.argv.(1) in
  let prev = ref "" in
  let n = ref 0 in
  List.iter
    (fun roh ->
      let zeile = ohne_cr roh in
      if zeile <> "" then begin
        match String.split_on_char '\t' zeile with
        | [ a; b; c; d; e; kette ] ->
            incr n;
            let eingabe = String.concat "|" [ !prev; a; b; c; d; e ] in
            if sha256_hex eingabe <> kette then begin
              Printf.printf "unterbrochen %d\n" !n;
              exit 1
            end;
            prev := kette
        | _ ->
            Printf.printf "ungueltig %d\n" (!n + 1);
            exit 2
      end)
    (String.split_on_char '\n' text);
  Printf.printf "intakt %d\n" !n
