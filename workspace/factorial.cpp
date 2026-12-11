#include <bits/stdc++.h>
using namespace std;

// Function to compute factorial recursively
unsigned long long factorial(unsigned int n) {
    if (n == 0 || n == 1) return 1ULL;
    return n * factorial(n - 1);
}

int main() {
    unsigned int n;
    cout << "Enter a non-negative integer: ";
    if (!(cin >> n)) {
        cerr << "Invalid input!" << endl;
        return 1;
    }
    unsigned long long result = factorial(n);
    cout << n << "! = " << result << endl;
    return 0;
}
