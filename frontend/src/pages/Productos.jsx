import { useState, useEffect } from 'react'
import { inventarioApi, mediaApi, resolveMediaUrl } from '../services/api'
import { Plus, Search, Edit2, Trash2, Package, X, Upload, Image as ImageIcon } from 'lucide-react'

export default function Productos() {
  const [productos, setProductos] = useState([])
  const [categorias, setCategorias] = useState([])
  const [loading, setLoading] = useState(true)
  const [busqueda, setBusqueda] = useState('')
  const [categoriaFiltro, setCategoriaFiltro] = useState('')
  const [modalOpen, setModalOpen] = useState(false)
  const [productoEdit, setProductoEdit] = useState(null)

  useEffect(() => {
    loadData()
  }, [])

  useEffect(() => {
    const timer = setTimeout(() => {
      loadProductos()
    }, 300)
    return () => clearTimeout(timer)
  }, [busqueda, categoriaFiltro])

  const loadData = async () => {
    try {
      const [prods, cats] = await Promise.all([
        inventarioApi.getProductos(),
        inventarioApi.getCategorias()
      ])
      setProductos(prods.items || [])
      setCategorias(cats)
    } catch (error) {
      console.error('Error loading data:', error)
    } finally {
      setLoading(false)
    }
  }

  const loadProductos = async () => {
    try {
      const params = {}
      if (busqueda) params.busqueda = busqueda
      if (categoriaFiltro) params.categoria_id = categoriaFiltro
      const data = await inventarioApi.getProductos(params)
      setProductos(data.items || [])
    } catch (error) {
      console.error('Error loading products:', error)
    }
  }

  const handleDelete = async (id) => {
    if (!confirm('¿Desactivar este producto?')) return
    try {
      await inventarioApi.deleteProducto(id)
      loadProductos()
    } catch (error) {
      alert(error.message)
    }
  }

  const openModal = (producto = null) => {
    setProductoEdit(producto)
    setModalOpen(true)
  }

  const closeModal = () => {
    setModalOpen(false)
    setProductoEdit(null)
  }

  const handleSave = async (data) => {
    try {
      if (productoEdit) {
        await inventarioApi.updateProducto(productoEdit.id, data)
      } else {
        await inventarioApi.createProducto(data)
      }
      closeModal()
      loadProductos()
    } catch (error) {
      alert(error.message)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Productos y Servicios</h1>
          <p className="text-gray-500">{productos.length} registrados (con soporte de foto y ficha técnica para Proformas .odt)</p>
        </div>
        <button onClick={() => openModal()} className="btn btn-primary flex items-center gap-2">
          <Plus className="w-5 h-5" />
          Nuevo producto
        </button>
      </div>

      {/* Filtros */}
      <div className="flex flex-col sm:flex-row gap-4">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
          <input
            type="text"
            placeholder="Buscar por nombre o código..."
            value={busqueda}
            onChange={(e) => setBusqueda(e.target.value)}
            className="input pl-10"
          />
        </div>
        <select
          value={categoriaFiltro}
          onChange={(e) => setCategoriaFiltro(e.target.value)}
          className="input w-full sm:w-48"
        >
          <option value="">Todas las categorías</option>
          {categorias.map((cat) => (
            <option key={cat.id} value={cat.id}>{cat.nombre}</option>
          ))}
        </select>
      </div>

      {/* Lista de productos */}
      {productos.length === 0 ? (
        <div className="card text-center py-12">
          <Package className="w-16 h-16 text-gray-300 mx-auto mb-4" />
          <p className="text-gray-500">No hay productos</p>
          <button onClick={() => openModal()} className="btn btn-primary mt-4">
            Crear primer producto
          </button>
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {productos.map((producto) => {
            const fotoRaw = producto.foto_url || producto.variantes?.[0]?.foto_url
            const fotoSrc = resolveMediaUrl(fotoRaw)
            return (
              <div key={producto.id} className="card hover:shadow-md transition-shadow flex flex-col justify-between">
                <div>
                  <div className="flex items-start gap-3 justify-between">
                    {fotoSrc ? (
                      <img
                        src={fotoSrc}
                        alt={producto.nombre}
                        className="w-16 h-16 rounded-lg object-contain border border-gray-200 bg-white shrink-0 p-1"
                      />
                    ) : (
                      <div className="w-16 h-16 rounded-lg border border-dashed border-gray-200 bg-gray-50 flex items-center justify-center text-gray-300 shrink-0">
                        <ImageIcon className="w-6 h-6" />
                      </div>
                    )}
                    <div className="flex-1 min-w-0">
                      <h3 className="font-semibold text-gray-900 truncate">{producto.nombre}</h3>
                      {producto.codigo_barras && (
                        <p className="text-xs text-gray-500">{producto.codigo_barras}</p>
                      )}
                      {producto.descripcion && (
                        <p className="text-xs text-gray-500 mt-1 line-clamp-2 whitespace-pre-line">
                          {producto.descripcion}
                        </p>
                      )}
                    </div>
                    <div className="flex gap-1 ml-1 shrink-0">
                      <button
                        onClick={() => openModal(producto)}
                        className="p-2 text-gray-400 hover:text-primary-600 hover:bg-primary-50 rounded-lg"
                      >
                        <Edit2 className="w-4 h-4" />
                      </button>
                      <button
                        onClick={() => handleDelete(producto.id)}
                        className="p-2 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded-lg"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                </div>

                <div>
                  <div className="mt-4 flex items-center justify-between">
                    <span className="text-2xl font-bold text-primary-600">
                      Bs. {Number(producto.precio_venta || 0).toFixed(2)}
                    </span>
                    <span className={`badge ${producto.activo ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-600'}`}>
                      {producto.activo ? 'Activo' : 'Inactivo'}
                    </span>
                  </div>

                  <div className="mt-2 text-sm text-gray-500">
                    {producto.unidad_medida} • {producto.es_servicio ? 'Servicio' : 'Producto'}
                  </div>
                </div>
              </div>
            )
          })}
        </div>
      )}

      {/* Modal */}
      {modalOpen && (
        <ProductoModal
          producto={productoEdit}
          categorias={categorias}
          onClose={closeModal}
          onSave={handleSave}
        />
      )}
    </div>
  )
}

function ProductoModal({ producto, categorias, onClose, onSave }) {
  const varianteDefault = producto?.variantes?.[0]
  const [form, setForm] = useState({
    nombre: producto?.nombre || '',
    descripcion: producto?.descripcion || '',
    categoria_id: producto?.categoria_id || '',
    codigo_barras: producto?.codigo_barras || '',
    unidad_medida: producto?.unidad_medida || 'unidad',
    precio_venta: varianteDefault?.precio_venta || producto?.precio_venta || '',
    precio_costo: varianteDefault?.precio_costo || '',
    sku: varianteDefault?.sku || '',
    foto_url: varianteDefault?.foto_url || producto?.foto_url || '',
    es_servicio: producto?.es_servicio || false,
  })
  const [saving, setSaving] = useState(false)
  const [uploadingFoto, setUploadingFoto] = useState(false)

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    setUploadingFoto(true)
    try {
      const uploaded = await mediaApi.uploadImagen(file, false)
      setForm((prev) => ({ ...prev, foto_url: uploaded.url }))
    } catch (error) {
      alert(error.message || 'No se pudo subir la imagen')
    } finally {
      setUploadingFoto(false)
      e.target.value = ''
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setSaving(true)

    const data = {
      ...form,
      descripcion: form.descripcion?.trim() || null,
      foto_url: form.foto_url?.trim() || null,
      precio_venta: form.precio_venta !== '' ? Number(form.precio_venta) : null,
      precio_costo: form.precio_costo !== '' ? Number(form.precio_costo) : null,
      categoria_id: form.categoria_id || null,
    }

    await onSave(data)
    setSaving(false)
  }

  const previewUrl = resolveMediaUrl(form.foto_url)

  return (
    <div className="fixed inset-0 bg-gray-900/50 z-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-xl shadow-xl w-full max-w-lg max-h-[92vh] overflow-y-auto">
        <div className="flex items-center justify-between p-4 border-b">
          <h2 className="text-lg font-semibold">
            {producto ? 'Editar producto / servicio' : 'Nuevo producto / servicio'}
          </h2>
          <button onClick={onClose} className="p-2 hover:bg-gray-100 rounded-lg">
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-4 space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Nombre *</label>
            <input
              type="text"
              value={form.nombre}
              onChange={(e) => setForm({ ...form, nombre: e.target.value })}
              className="input"
              placeholder="Ej: Cámara Domo Metálica Exterior 5MP"
              required
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Descripción técnica para Proforma (.odt)
            </label>
            <textarea
              rows={4}
              value={form.descripcion}
              onChange={(e) => setForm({ ...form, descripcion: e.target.value })}
              className="input font-mono text-xs"
              placeholder={"• CAMARA DOMO METALICA DE EXTERIORES\n• 5MP*1/4\"CMOS\n• LENTE 2.8MM\n• IP67 A PRUEBA DE AGUA"}
            />
            <p className="text-xs text-gray-400 mt-1">
              Cada línea con • o - se exportará como viñeta en la columna DESCRIPCION de LibreOffice Writer.
            </p>
          </div>

          {/* Imagen del Modelo para la columna MODELO de la Proforma */}
          <div className="p-3 bg-gray-50 rounded-lg border border-gray-200 space-y-2">
            <label className="block text-sm font-medium text-gray-700">
              Foto / Imagen para columna MODELO (.odt)
            </label>
            <div className="flex items-center gap-3">
              {previewUrl ? (
                <img
                  src={previewUrl}
                  alt="Vista previa"
                  className="w-16 h-16 object-contain bg-white border rounded-lg p-1 shrink-0"
                />
              ) : (
                <div className="w-16 h-16 bg-white border border-dashed rounded-lg flex items-center justify-center text-gray-300 shrink-0">
                  <ImageIcon className="w-6 h-6" />
                </div>
              )}
              <div className="flex-1 space-y-2">
                <div className="flex items-center gap-2">
                  <label className="btn btn-secondary text-xs py-1.5 px-3 cursor-pointer inline-flex items-center gap-1.5">
                    <Upload className="w-4 h-4" />
                    {uploadingFoto ? 'Subiendo...' : 'Subir imagen'}
                    <input
                      type="file"
                      accept="image/png,image/jpeg,image/webp"
                      onChange={handleFileUpload}
                      disabled={uploadingFoto}
                      className="hidden"
                    />
                  </label>
                  {form.foto_url && (
                    <button
                      type="button"
                      onClick={() => setForm({ ...form, foto_url: '' })}
                      className="text-xs text-red-600 hover:underline"
                    >
                      Quitar
                    </button>
                  )}
                </div>
                <input
                  type="text"
                  value={form.foto_url}
                  onChange={(e) => setForm({ ...form, foto_url: e.target.value })}
                  className="input text-xs py-1.5"
                  placeholder="O pega una URL de imagen (https://...)"
                />
              </div>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Categoría</label>
              <select
                value={form.categoria_id}
                onChange={(e) => setForm({ ...form, categoria_id: e.target.value })}
                className="input"
              >
                <option value="">Sin categoría</option>
                {categorias.map((cat) => (
                  <option key={cat.id} value={cat.id}>{cat.nombre}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                SKU / Modelo corto
              </label>
              <input
                type="text"
                value={form.sku}
                onChange={(e) => setForm({ ...form, sku: e.target.value })}
                className="input"
                placeholder="Ej: XVR4108HS"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Precio venta (Bs.) *</label>
              <input
                type="number"
                step="0.01"
                min="0"
                value={form.precio_venta}
                onChange={(e) => setForm({ ...form, precio_venta: e.target.value })}
                className="input"
                required={!producto}
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Precio costo (Bs.)</label>
              <input
                type="number"
                step="0.01"
                min="0"
                value={form.precio_costo}
                onChange={(e) => setForm({ ...form, precio_costo: e.target.value })}
                className="input"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Código de barras</label>
              <input
                type="text"
                value={form.codigo_barras}
                onChange={(e) => setForm({ ...form, codigo_barras: e.target.value })}
                className="input"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Unidad</label>
              <select
                value={form.unidad_medida}
                onChange={(e) => setForm({ ...form, unidad_medida: e.target.value })}
                className="input"
              >
                <option value="unidad">Unidad</option>
                <option value="metro">Metro</option>
                <option value="kit">Kit</option>
                <option value="servicio">Servicio</option>
                <option value="kg">Kilogramo</option>
                <option value="litro">Litro</option>
              </select>
            </div>
          </div>

          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={form.es_servicio}
              onChange={(e) => setForm({ ...form, es_servicio: e.target.checked })}
              className="w-4 h-4 rounded border-gray-300 text-primary-600 focus:ring-primary-500"
            />
            <span className="text-sm text-gray-700">
              Es un servicio / mano de obra (no descuenta stock; usa escudo del negocio si no tiene foto)
            </span>
          </label>

          <div className="flex gap-3 pt-4">
            <button type="button" onClick={onClose} className="btn btn-secondary flex-1">
              Cancelar
            </button>
            <button type="submit" disabled={saving || uploadingFoto} className="btn btn-primary flex-1">
              {saving ? 'Guardando...' : 'Guardar'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
