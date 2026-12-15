// SPDX-License-Identifier: Apache-2.0
// Copyright (c) 2026 lamin-16

// Referenz-Prüfer in Zig (getestet mit 0.13.0). Nutzung: pruefkette DATEI
const std = @import("std");

pub fn main() !void {
    var gpa = std.heap.GeneralPurposeAllocator(.{}){};
    defer _ = gpa.deinit();
    const alloc = gpa.allocator();

    const args = try std.process.argsAlloc(alloc);
    defer std.process.argsFree(alloc, args);
    const out = std.io.getStdOut().writer();
    if (args.len != 2) {
        try std.io.getStdErr().writer().print("Nutzung: pruefkette DATEI\n", .{});
        std.process.exit(2);
    }
    const data = try std.fs.cwd().readFileAlloc(alloc, args[1], 64 * 1024 * 1024);
    defer alloc.free(data);

    var prev: []u8 = try alloc.alloc(u8, 0);
    defer alloc.free(prev);
    var n: usize = 0;
    var lines = std.mem.splitScalar(u8, data, '\n');
    while (lines.next()) |raw| {
        const line = std.mem.trimRight(u8, raw, "\r");
        if (line.len == 0) continue;
        var felder: [6][]const u8 = undefined;
        var it = std.mem.splitScalar(u8, line, '\t');
        var k: usize = 0;
        while (it.next()) |f| {
            if (k < 6) felder[k] = f;
            k += 1;
        }
        if (k != 6) {
            try out.print("ungueltig {d}\n", .{n + 1});
            std.process.exit(2);
        }
        n += 1;
        const roh = try std.mem.join(alloc, "|", &[_][]const u8{ prev, felder[0], felder[1], felder[2], felder[3], felder[4] });
        defer alloc.free(roh);
        var digest: [32]u8 = undefined;
        std.crypto.hash.sha2.Sha256.hash(roh, &digest, .{});
        const hex = std.fmt.bytesToHex(digest, .lower);
        if (!std.mem.eql(u8, &hex, felder[5])) {
            try out.print("unterbrochen {d}\n", .{n});
            std.process.exit(1);
        }
        alloc.free(prev);
        prev = try alloc.dupe(u8, felder[5]);
    }
    try out.print("intakt {d}\n", .{n});
}
