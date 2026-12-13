import { Route, Routes } from 'react-router-dom'

import Layout from './components/Layout'
import Home from './pages/Home'
import Kriteria from './pages/Kriteria'
import Login from './pages/Login'
import Model from './pages/Model'
import Panduan from './pages/Panduan'
import Pengguna from './pages/Pengguna'
import Penilaian from './pages/Penilaian'
import Peringkat from './pages/Peringkat'
import Prediksi from './pages/Prediksi'
import RiwayatPrediksi from './pages/RiwayatPrediksi'
import Unit from './pages/Unit'

export default function App() {
  return (
    <Routes>
      <Route path="login" element={<Login />} />
      <Route element={<Layout />}>
        <Route index element={<Home />} />
        <Route path="kriteria" element={<Kriteria />} />
        <Route path="unit" element={<Unit />} />
        <Route path="penilaian" element={<Penilaian />} />
        <Route path="peringkat" element={<Peringkat />} />
        <Route path="model" element={<Model />} />
        <Route path="prediksi" element={<Prediksi />} />
        <Route path="riwayat-prediksi" element={<RiwayatPrediksi />} />
        <Route path="panduan" element={<Panduan />} />
        <Route path="pengguna" element={<Pengguna />} />
      </Route>
    </Routes>
  )
}
