--  SPDX-License-Identifier: Apache-2.0
--  Copyright (c) 2026 lamin-16
--
--  Referenz-Pruefer in Ada (GNAT). Nutzung: pruefkette DATEI
with Ada.Text_IO;           use Ada.Text_IO;
with Ada.Command_Line;
with Ada.Strings.Unbounded; use Ada.Strings.Unbounded;
with Ada.Characters.Latin_1;
with GNAT.SHA256;

procedure Pruefkette is
   package CL renames Ada.Command_Line;
   Tab    : constant Character := Ada.Characters.Latin_1.HT;
   CR     : constant Character := Ada.Characters.Latin_1.CR;
   Datei  : File_Type;
   Prev   : Unbounded_String := Null_Unbounded_String;
   N      : Natural := 0;
   Felder : array (1 .. 6) of Unbounded_String;
begin
   if CL.Argument_Count /= 1 then
      Put_Line (Standard_Error, "Nutzung: pruefkette DATEI");
      CL.Set_Exit_Status (2);
      return;
   end if;

   Open (Datei, In_File, CL.Argument (1));
   while not End_Of_File (Datei) loop
      declare
         Raw   : constant String := Get_Line (Datei);
         Last  : Natural := Raw'Last;
         K     : Natural := 0;
         Start : Natural := Raw'First;
      begin
         if Raw'Length > 0 and then Raw (Raw'Last) = CR then
            Last := Raw'Last - 1;
         end if;
         if Last >= Raw'First then
            Start := Raw'First;
            for I in Raw'First .. Last loop
               if Raw (I) = Tab then
                  K := K + 1;
                  if K <= 6 then
                     Felder (K) := To_Unbounded_String (Raw (Start .. I - 1));
                  end if;
                  Start := I + 1;
               end if;
            end loop;
            K := K + 1;
            if K <= 6 then
               Felder (K) := To_Unbounded_String (Raw (Start .. Last));
            end if;
            if K /= 6 then
               Put_Line ("ungueltig" & Natural'Image (N + 1));
               CL.Set_Exit_Status (2);
               return;
            end if;
            N := N + 1;
            if GNAT.SHA256.Digest
                 (To_String (Prev) & "|" & To_String (Felder (1)) & "|"
                  & To_String (Felder (2)) & "|" & To_String (Felder (3)) & "|"
                  & To_String (Felder (4)) & "|" & To_String (Felder (5)))
               /= To_String (Felder (6))
            then
               Put_Line ("unterbrochen" & Natural'Image (N));
               CL.Set_Exit_Status (1);
               return;
            end if;
            Prev := Felder (6);
         end if;
      end;
   end loop;
   Put_Line ("intakt" & Natural'Image (N));
end Pruefkette;
