import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter, Routes, Route, Link } from 'react-router-dom'
import PackagingPage from './pages/PackagingPage'
import Schedule1Page from './pages/Schedule1Page'
import QDPage from './pages/QDPage'
import './index.css'

function App() {
  return (
    <BrowserRouter>
      <div className="app">
        <nav className="navbar">
          <h1>EICS Canada</h1>
          <div className="nav-links">
            <Link to="/packaging">Pack Builder</Link>
            <Link to="/schedule1">Consignment Builder</Link>
            <Link to="/qd">QD Calculator</Link>
          </div>
        </nav>

        <main className="main-content">
          <Routes>
            <Route path="/" element={<PackagingPage />} />
            <Route path="/packaging" element={<PackagingPage />} />
            <Route path="/schedule1" element={<Schedule1Page />} />
            <Route path="/qd" element={<QDPage />} />
          </Routes>
        </main>

        <footer className="footer">
          <p>EICS v0.1.0-alpha • Canada Explosives Regulations 2013</p>
        </footer>
      </div>
    </BrowserRouter>
  )
}

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
)
