import React from 'react';

export default function App() {
    return (
        <div>
            <header>
                <h1>Clinic Dashboard</h1>
            </header>
            <nav>
                <ul>
                    <li><a href="#appointments">Appointments</a></li>
                    <li><a href="#doctors">Doctors</a></li>
                    <li><a href="#patients">Patients</a></li>
                    <li><a href="#reports">Reports</a></li>
                </ul>
            </nav>
            <main>
                <section id="appointments" className="card">
                    <h2>Today's Appointments</h2>
                    <p>12 appointments scheduled.</p>
                </section>
                <section id="doctors" className="card">
                    <h2>Doctors On Duty</h2>
                    <p>5 doctors available.</p>
                </section>
                <section id="patients" className="card">
                    <h2>Patients Waiting</h2>
                    <p>8 patients in the waiting room.</p>
                </section>
                <section id="reports" className="card">
                    <h2>Monthly Reports</h2>
                    <p>Revenue: $45,000<br/>New Patients: 120</p>
                </section>
            </main>
            <footer>
                <p>&copy; 2026 Clinic Management System</p>
            </footer>
        </div>
    );
}
