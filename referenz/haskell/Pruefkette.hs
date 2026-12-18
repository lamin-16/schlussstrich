-- SPDX-License-Identifier: Apache-2.0
-- Copyright (c) 2026 lamin-16

-- | Referenz-Pruefer in Haskell. Nutzung: pruefkette DATEI
module Main (main) where

import Data.Bits (complement, rotateR, shiftL, shiftR, xor, (.&.), (.|.))
import qualified Data.ByteString as B
import qualified Data.ByteString.Char8 as BC
import Data.List (foldl')
import Data.Word (Word32, Word8)
import Numeric (showHex)
import System.Environment (getArgs)
import System.Exit (ExitCode (..), exitWith)
import System.IO (hPutStrLn, stderr)

k :: [Word32]
k =
  [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2
  ]

h0 :: [Word32]
h0 =
  [
    0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19
  ]

pad :: [Word8] -> [Word8]
pad msg = msg ++ [0x80] ++ replicate z 0 ++ lenBytes
  where
    l = length msg
    z = (55 - l) `mod` 64
    bits = fromIntegral l * 8 :: Integer
    lenBytes = [fromIntegral (bits `shiftR` (8 * i)) | i <- [7, 6 .. 0]]

chunks :: [a] -> [[a]]
chunks [] = []
chunks xs = let (a, b) = splitAt 64 xs in a : chunks b

toWords :: [Word8] -> [Word32]
toWords (a : b : c : d : rest) =
  ( (fromIntegral a `shiftL` 24)
      .|. (fromIntegral b `shiftL` 16)
      .|. (fromIntegral c `shiftL` 8)
      .|. fromIntegral d
  )
    : toWords rest
toWords _ = []

schedule :: [Word32] -> [Word32]
schedule w16 = foldl' step w16 [16 .. 63]
  where
    step ws i =
      ws
        ++ [ (ws !! (i - 16)) + s0 (ws !! (i - 15)) + (ws !! (i - 7)) + s1 (ws !! (i - 2)) ]
    s0 x = rotateR x 7 `xor` rotateR x 18 `xor` shiftR x 3
    s1 x = rotateR x 17 `xor` rotateR x 19 `xor` shiftR x 10

compress :: [Word32] -> [Word8] -> [Word32]
compress hs blk = zipWith (+) hs (foldl' runde hs (zip k w))
  where
    w = schedule (toWords blk)
    runde [a, b, c, d, e, f, g, h] (ki, wi) =
      let s1 = rotateR e 6 `xor` rotateR e 11 `xor` rotateR e 25
          ch = (e .&. f) `xor` (complement e .&. g)
          t1 = h + s1 + ch + ki + wi
          s0 = rotateR a 2 `xor` rotateR a 13 `xor` rotateR a 22
          maj = (a .&. b) `xor` (a .&. c) `xor` (b .&. c)
          t2 = s0 + maj
       in [t1 + t2, a, b, c, d + t1, e, f, g]
    runde st _ = st

sha256hex :: B.ByteString -> String
sha256hex bs = concatMap hex8 (foldl' compress h0 (chunks (pad (B.unpack bs))))
  where
    hex8 x = let s = showHex x "" in replicate (8 - length s) '0' ++ s

ohneCr :: B.ByteString -> B.ByteString
ohneCr z
  | not (B.null z) && B.last z == 13 = B.init z
  | otherwise = z

pruefe :: [B.ByteString] -> B.ByteString -> Int -> IO ()
pruefe [] _ n = putStrLn ("intakt " ++ show n)
pruefe (z : zs) prev n =
  case B.split 9 z of
    [a, b, c, d, e, kette] -> do
      let roh = B.intercalate (BC.pack "|") [prev, a, b, c, d, e]
      if BC.pack (sha256hex roh) == kette
        then pruefe zs kette (n + 1)
        else putStrLn ("unterbrochen " ++ show (n + 1)) >> exitWith (ExitFailure 1)
    _ -> putStrLn ("ungueltig " ++ show (n + 1)) >> exitWith (ExitFailure 2)

main :: IO ()
main = do
  args <- getArgs
  case args of
    [pfad] -> do
      daten <- B.readFile pfad
      pruefe (filter (not . B.null) (map ohneCr (B.split 10 daten))) B.empty 0
    _ -> hPutStrLn stderr "Nutzung: pruefkette DATEI" >> exitWith (ExitFailure 2)
