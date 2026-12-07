<?php

namespace Tests\Support;

use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Hash;

// Typed-spec variant: custom primary key, hashed (hidden) password fields and defaults.
trait ResourceFixtures
{
    private static function contract(): array
    {
        return json_decode(file_get_contents(dirname(__DIR__, 2).'/critic/contract.json'), true, 512, JSON_THROW_ON_ERROR);
    }

    private static function key(): string
    {
        return self::contract()['key'];
    }

    private function body(string $role = 'new'): array
    {
        return self::contract()['fixtures'][$role];
    }

    private function uri($id = null): string
    {
        return '/api/'.self::contract()['spec']['resource'].($id === null ? '' : '/'.$id);
    }

    private function table(): string
    {
        return self::contract()['spec']['resource'];
    }

    private function insert(string $role)
    {
        $row = $this->body($role);
        foreach (self::contract()['hidden'] as $field) $row[$field] = Hash::make($row[$field]);
        $row += ['created_at' => '2026-01-01 00:00:00', 'updated_at' => '2026-01-01 00:00:00'];
        if (self::key() === 'id') return DB::table($this->table())->insertGetId($row);
        DB::table($this->table())->insert($row);
        return $row[self::key()];
    }

    private function missingId()
    {
        return self::key() === 'id' ? 999999 : $this->body('missing')[self::key()];
    }

    private function idAfter($id, array $body)
    {
        return $body[self::key()] ?? $id;
    }

    private function rows(): array
    {
        return DB::table($this->table())->orderBy(self::key())->get()->map(fn ($row) => (array) $row)->all();
    }

    private function row($id): array
    {
        return (array) DB::table($this->table())->where(self::key(), $id)->first();
    }

    private function visible(array $body): array
    {
        return array_diff_key($body, array_flip(self::contract()['hidden']));
    }

    private function assertRecord($response, $id, array $body): void
    {
        $response->assertJsonPath('data.'.self::key(), $id);
        foreach ($this->visible($body) as $field => $value) $response->assertJsonPath('data.'.$field, $value);
        foreach (self::contract()['hidden'] as $field) $response->assertJsonMissingPath('data.'.$field);
    }

    private function assertStored($id, array $body): void
    {
        $this->assertDatabaseHas($this->table(), [self::key() => $id] + $this->visible($body));
        $row = (array) DB::table($this->table())->where(self::key(), $id)->first();
        foreach (self::contract()['hidden'] as $field) {
            if (!array_key_exists($field, $body)) continue;
            $this->assertNotSame($body[$field], $row[$field], $field.' disimpan tanpa hash.');
            $this->assertTrue(Hash::check($body[$field], $row[$field]), $field.' bukan hash dari nilai yang dikirim.');
        }
    }

    private function createdId($response, array $body)
    {
        $id = $response->json('data.'.self::key());
        self::key() === 'id' ? $this->assertIsInt($id) : $this->assertSame($body[self::key()], $id);
        return $id;
    }
}
