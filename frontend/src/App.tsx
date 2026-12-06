import { Route, Routes } from 'react-router-dom'

import Layout from './components/Layout'
import Home from './pages/Home'
import Placeholder from './pages/Placeholder'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Home />} />
        <Route path="kriteria" element={<Placeholder title="Kriteria dan Skala" owner="Yusuf" />} />
        <Route path="unit" element={<Placeholder title="Unit Komputer" owner="Yusuf" />} />
        <Route path="penilaian" element={<Placeholder title="Input Penilaian" owner="Yusuf" />} />
        <Route path="peringkat" element={<Placeholder title="Peringkat WP" owner="Adam dan Yusuf" />} />
        <Route path="prediksi" element={<Placeholder title="Prediksi" owner="Narendra" />} />
      </Route>
    </Routes>
  )
}
