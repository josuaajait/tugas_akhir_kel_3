<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;
use App\Models\Customer;
use Illuminate\Support\Facades\Validator;

class CustomerController extends Controller
{
    public function index()
    {
        $customers = Customer::all();
        return response()->json(['data' => $customers]);
    }

    public function store(Request $request)
    {
        $validatedData = $request->validate([
            'customer_code' => ['required', 'string', 'min:5', 'max:5', Rule::unique('customers')->ignore(null, 'customer_code')],
            'company_name' => ['required', 'string', 'max:40'],
            'contact_name' => ['nullable', 'string', 'max:30'],
            'contact_title' => ['nullable', 'string', 'max:30'],
            'address' => ['nullable', 'string', 'max:60'],
            'city' => ['nullable', 'string', 'max:15'],
            'region' => ['nullable', 'string', 'max:15'],
            'postal_code' => ['nullable', 'string', 'max:10'],
            'country' => ['nullable', 'string', 'max:15'],
            'phone' => ['nullable', 'string', 'max:24'],
            'fax' => ['nullable', 'string', 'max:24'],
        ]);

        $customer = Customer::create($validatedData);

        return response()->json(['data' => $customer], 201);
    }

    public function show(string $id)
    {
        $customer = Customer::where('customer_code', $id)->first();

        if (!$customer) {
            return response()->json(['error' => 'Customer not found'], 404);
        }

        return response()->json(['data' => $customer]);
    }

    public function update(Request $request, string $id)
    {
        $customer = Customer::where('customer_code', $id)->first();

        if (!$customer) {
            return response()->json(['error' => 'Customer not found'], 404);
        }

        $validatedData = $request->validate([
            'customer_code' => ['required', 'string', 'min:5', 'max:5', Rule::unique('customers')->ignore($customer, 'customer_code')],
            'company_name' => ['required', 'string', 'max:40'],
            'contact_name' => ['nullable', 'string', 'max:30'],
            'contact_title' => ['nullable', 'string', 'max:30'],
            'address' => ['nullable', 'string', 'max:60'],
            'city' => ['nullable', 'string', 'max:15'],
            'region' => ['nullable', 'string', 'max:15'],
            'postal_code' => ['nullable', 'string', 'max:10'],
            'country' => ['nullable', 'string', 'max:15'],
            'phone' => ['nullable', 'string', 'max:24'],
            'fax' => ['nullable', 'string', 'max:24'],
        ]);

        $customer->update($validatedData);

        return response()->json(['data' => $customer]);
    }

    public function destroy(string $id)
    {
        $customer = Customer::where('customer_code', $id)->first();

        if (!$customer) {
            return response()->json(['error' => 'Customer not found'], 404);
        }

        $customer->delete();

        return response()->json([], 204);
    }
}
