<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;
use App\Models\Siswa;

class SiswaController extends Controller
{
    public function index()
    {
        $siswas = Siswa::all();
        return response()->json(['data' => $siswas], 200);
    }

    public function store(Request $request)
    {
        $validatedData = $request->validate([
            'nama' => 'required|string',
            'nis' => 'required|string|unique:siswa,nis'
        ]);

        $siswa = Siswa::create($validatedData);

        return response()->json(['data' => $siswa], 201);
    }

    public function show(string $id)
    {
        $siswa = Siswa::find($id);

        if (!$siswa) {
            return response()->json(['error' => 'Siswa not found'], 404);
        }

        return response()->json(['data' => $siswa], 200);
    }

    public function update(Request $request, string $id)
    {
        $siswa = Siswa::find($id);

        if (!$siswa) {
            return response()->json(['error' => 'Siswa not found'], 404);
        }

        $validatedData = $request->validate([
            'nama' => 'required|string',
            'nis' => 'required|string|unique:siswa,nis,' . $id
        ]);

        $siswa->update($validatedData);

        return response()->json(['data' => $siswa], 200);
    }

    public function destroy(string $id)
    {
        $siswa = Siswa::find($id);

        if (!$siswa) {
            return response()->json(['error' => 'Siswa not found'], 404);
        }

        $siswa->delete();

        return response()->json([], 204);
    }
}