import { useState, useEffect } from 'react'
import { cotizacionesApi, mediaApi, resolveMediaUrl } from '../services/api'
import { X, Upload, Image as ImageIcon, Save, CheckCircle2 } from 'lucide-react'

export default function ConfigPlantillaModal({ onClose, onSaved }) {
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [uploadingWm, setUploadingWm] = useState(false)
  const [uploadingLogoSrv, setUploadingLogoSrv] = useState(false)

  const [form, setForm] = useState({
    correlativo_inicial: 1001,
    marca_agua_url: '',
    logo_servicio_url: '',
    pie_pagina_linea1: '',
    pie_pagina_linea2: '',
    localidad_default: 'Apolo',
    saludo_default: 'Distinguido Sr:',
    subtitulo_caracteristicas_default: 'El sistema cuenta con las siguientes características:',
    nota_tecnica_default: '',
    marca_default: '',
    garantia_servicio_default: '12 Meses.',
    tiempo_entrega_default: '4 días Hábiles',
    forma_pago_default: 'al contado una vez concluido la instalación.',
    duracion_oferta_default: '30 días.',
    lugar_entrega_default: 'Domicilio del cliente.',
    moneda_texto_default: 'Expresados en Bolivianos.',
    despedida_default: 'Un Cordial Saludo.',
    firmante_nombre_default: '',
    firmante_cargo_default: 'INGENIERO DE PROYECTOS',
  })

  useEffect(() => {
    const cargar = async () => {
      try {
        const cfg = await cotizacionesApi.getConfiguracion()
        setForm({
          correlativo_inicial: cfg.correlativo_inicial ?? 1001,
          marca_agua_url: cfg.marca_agua_url || '',
          logo_servicio_url: cfg.logo_servicio_url || '',
          pie_pagina_linea1: cfg.pie_pagina_linea1 || '',
          pie_pagina_linea2: cfg.pie_pagina_linea2 || '',
          localidad_default: cfg.localidad_default || 'Apolo',
          saludo_default: cfg.saludo_default || 'Distinguido Sr:',
          subtitulo_caracteristicas_default:
            cfg.subtitulo_caracteristicas_default ||
            'El sistema cuenta con las siguientes características:',
          nota_tecnica_default: cfg.nota_tecnica_default || '',
          marca_default: cfg.marca_default || '',
          garantia_servicio_default: cfg.garantia_servicio_default || '',
          tiempo_entrega_default: cfg.tiempo_entrega_default || '',
          forma_pago_default: cfg.forma_pago_default || '',
          duracion_oferta_default: cfg.duracion_oferta_default || '',
          lugar_entrega_default: cfg.lugar_entrega_default || '',
          moneda_texto_default: cfg.moneda_texto_default || '',
          despedida_default: cfg.despedida_default || 'Un Cordial Saludo.',
          firmante_nombre_default: cfg.firmante_nombre_default || '',
          firmante_cargo_default: cfg.firmante_cargo_default || '',
        })
      } catch (err) {
        alert(err.message || 'No se pudo cargar la configuración de plantilla')
      } finally {
        setLoading(false)
      }
    }
    cargar()
  }, [])

  const handleUpload = async (e, fieldName, setUploading) => {
    const file = e.target.files?.[0]
    if (!file) return
    setUploading(true)
    try {
      // preservarOriginal = true mantiene intacta la transparencia PNG subida por el usuario
      const res = await mediaApi.uploadImagen(file, true)
      setForm((prev) => ({ ...prev, [fieldName]: res.url }))
    } catch (err) {
      alert(err.message || 'Error al subir la imagen')
    } finally {
      setUploading(false)
      e.target.value = ''
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setSaving(true)
    try {
      const payload = {
        ...form,
        correlativo_inicial: Number(form.correlativo_inicial) || 1001,
        marca_agua_url: form.marca_agua_url?.trim() || null,
        logo_servicio_url: form.logo_servicio_url?.trim() || null,
      }
      const updated = await cotizacionesApi.updateConfiguracion(payload)
      onSaved?.(updated)
      onClose()
    } catch (err) {
      alert(err.message || 'Error guardando configuración')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="fixed inset-0 bg-gray-900/60 z-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-xl shadow-2xl w-full max-w-3xl max-h-[92vh] flex flex-col">
        <div className="flex items-center justify-between px-6 py-4 border-b">
          <div>
            <h2 className="text-lg font-bold text-gray-900">
              Configuración de Plantilla Proforma (.odt Writer)
            </h2>
            <p className="text-xs text-gray-500">
              Define tu marca de agua con transparencia, pie de página, correlativo y textos comerciales por defecto.
            </p>
          </div>
          <button onClick={onClose} className="p-2 hover:bg-gray-100 rounded-lg">
            <X className="w-5 h-5" />
          </button>
        </div>

        {loading ? (
          <div className="p-12 flex justify-center">
            <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-primary-600" />
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="p-6 overflow-y-auto space-y-6">
            {/* Marca de agua y logo de servicios */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="p-4 rounded-xl border border-gray-200 bg-gray-50 space-y-3">
                <div>
                  <h3 className="text-sm font-semibold text-gray-900">
                    Marca de agua de fondo (con transparencia)
                  </h3>
                  <p className="text-xs text-gray-500">
                    Se centra detrás del texto y la tabla en todas las páginas del .odt respetando tu transparencia PNG.
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  {form.marca_agua_url ? (
                    <img
                      src={resolveMediaUrl(form.marca_agua_url)}
                      alt="Marca de agua"
                      className="w-20 h-20 object-contain bg-white border rounded-lg p-1 shrink-0"
                    />
                  ) : (
                    <div className="w-20 h-20 bg-white border border-dashed rounded-lg flex items-center justify-center text-gray-300 shrink-0">
                      <ImageIcon className="w-7 h-7" />
                    </div>
                  )}
                  <div className="space-y-2">
                    <label className="btn btn-secondary text-xs py-1.5 px-3 cursor-pointer inline-flex items-center gap-1.5">
                      <Upload className="w-4 h-4" />
                      {uploadingWm ? 'Subiendo...' : 'Subir PNG transparente'}
                      <input
                        type="file"
                        accept="image/png,image/webp,image/jpeg"
                        onChange={(e) => handleUpload(e, 'marca_agua_url', setUploadingWm)}
                        disabled={uploadingWm}
                        className="hidden"
                      />
                    </label>
                    {form.marca_agua_url && (
                      <button
                        type="button"
                        onClick={() => setForm({ ...form, marca_agua_url: '' })}
                        className="block text-xs text-red-600 hover:underline"
                      >
                        Quitar marca de agua
                      </button>
                    )}
                  </div>
                </div>
              </div>

              <div className="p-4 rounded-xl border border-gray-200 bg-gray-50 space-y-3">
                <div>
                  <h3 className="text-sm font-semibold text-gray-900">
                    Escudo / Logo para Servicios (columna MODELO)
                  </h3>
                  <p className="text-xs text-gray-500">
                    Se usa en ítems de servicio/mano de obra sin foto propia (si se deja vacío, usa la marca de agua).
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  {form.logo_servicio_url ? (
                    <img
                      src={resolveMediaUrl(form.logo_servicio_url)}
                      alt="Logo servicios"
                      className="w-20 h-20 object-contain bg-white border rounded-lg p-1 shrink-0"
                    />
                  ) : (
                    <div className="w-20 h-20 bg-white border border-dashed rounded-lg flex items-center justify-center text-gray-300 shrink-0">
                      <ImageIcon className="w-7 h-7" />
                    </div>
                  )}
                  <div className="space-y-2">
                    <label className="btn btn-secondary text-xs py-1.5 px-3 cursor-pointer inline-flex items-center gap-1.5">
                      <Upload className="w-4 h-4" />
                      {uploadingLogoSrv ? 'Subiendo...' : 'Subir logo servicio'}
                      <input
                        type="file"
                        accept="image/png,image/webp,image/jpeg"
                        onChange={(e) => handleUpload(e, 'logo_servicio_url', setUploadingLogoSrv)}
                        disabled={uploadingLogoSrv}
                        className="hidden"
                      />
                    </label>
                    {form.logo_servicio_url && (
                      <button
                        type="button"
                        onClick={() => setForm({ ...form, logo_servicio_url: '' })}
                        className="block text-xs text-red-600 hover:underline"
                      >
                        Quitar logo
                      </button>
                    )}
                  </div>
                </div>
              </div>
            </div>

            {/* Numeración y Pie de Página */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  Correlativo inicial del año
                </label>
                <input
                  type="number"
                  min="1"
                  value={form.correlativo_inicial}
                  onChange={(e) => setForm({ ...form, correlativo_inicial: e.target.value })}
                  className="input"
                />
                <p className="text-[11px] text-gray-400 mt-1">Ej: 1001 genera No. 2026/1001</p>
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  Pie de página — Línea 1
                </label>
                <input
                  type="text"
                  value={form.pie_pagina_linea1}
                  onChange={(e) => setForm({ ...form, pie_pagina_linea1: e.target.value })}
                  placeholder="Ej: Ing. Edwin Rivero Antezana"
                  className="input"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  Pie de página — Línea 2
                </label>
                <input
                  type="text"
                  value={form.pie_pagina_linea2}
                  onChange={(e) => setForm({ ...form, pie_pagina_linea2: e.target.value })}
                  placeholder="Ej: Cel 76509789 - Apolo. Franz Tamayo"
                  className="input"
                />
              </div>
            </div>

            {/* Datos por defecto de cabecera y firma */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Localidad por defecto</label>
                <input
                  type="text"
                  value={form.localidad_default}
                  onChange={(e) => setForm({ ...form, localidad_default: e.target.value })}
                  className="input"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Saludo por defecto</label>
                <input
                  type="text"
                  value={form.saludo_default}
                  onChange={(e) => setForm({ ...form, saludo_default: e.target.value })}
                  className="input"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Nombre del firmante</label>
                <input
                  type="text"
                  value={form.firmante_nombre_default}
                  onChange={(e) => setForm({ ...form, firmante_nombre_default: e.target.value })}
                  placeholder="EDWIN RIVERO ANTEZANA"
                  className="input"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Cargo del firmante</label>
                <input
                  type="text"
                  value={form.firmante_cargo_default}
                  onChange={(e) => setForm({ ...form, firmante_cargo_default: e.target.value })}
                  placeholder="INGENIERO DE PROYECTOS"
                  className="input"
                />
              </div>
            </div>

            {/* Condiciones comerciales por defecto */}
            <div className="border-t pt-4 space-y-4">
              <h3 className="text-sm font-bold text-gray-900">
                Condiciones Comerciales y Nota Técnica por defecto
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div>
                  <label className="block text-xs font-medium text-gray-700 mb-1">Marca principal</label>
                  <input
                    type="text"
                    value={form.marca_default}
                    onChange={(e) => setForm({ ...form, marca_default: e.target.value })}
                    placeholder="Ej: DAHUA"
                    className="input"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-700 mb-1">Garantía de Servicio</label>
                  <input
                    type="text"
                    value={form.garantia_servicio_default}
                    onChange={(e) => setForm({ ...form, garantia_servicio_default: e.target.value })}
                    className="input"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-700 mb-1">Tiempo de entrega</label>
                  <input
                    type="text"
                    value={form.tiempo_entrega_default}
                    onChange={(e) => setForm({ ...form, tiempo_entrega_default: e.target.value })}
                    className="input"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-700 mb-1">Forma de pago</label>
                  <input
                    type="text"
                    value={form.forma_pago_default}
                    onChange={(e) => setForm({ ...form, forma_pago_default: e.target.value })}
                    className="input"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-700 mb-1">Duración de la oferta</label>
                  <input
                    type="text"
                    value={form.duracion_oferta_default}
                    onChange={(e) => setForm({ ...form, duracion_oferta_default: e.target.value })}
                    className="input"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-700 mb-1">Lugar de entrega</label>
                  <input
                    type="text"
                    value={form.lugar_entrega_default}
                    onChange={(e) => setForm({ ...form, lugar_entrega_default: e.target.value })}
                    className="input"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-medium text-gray-700 mb-1">Moneda / Expresión de precios</label>
                  <input
                    type="text"
                    value={form.moneda_texto_default}
                    onChange={(e) => setForm({ ...form, moneda_texto_default: e.target.value })}
                    className="input"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-700 mb-1">Frase de despedida</label>
                  <input
                    type="text"
                    value={form.despedida_default}
                    onChange={(e) => setForm({ ...form, despedida_default: e.target.value })}
                    className="input"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-gray-700 mb-1">
                  Nota técnica al pie de la tabla (Nota-.-)
                </label>
                <textarea
                  rows={2}
                  value={form.nota_tecnica_default}
                  onChange={(e) => setForm({ ...form, nota_tecnica_default: e.target.value })}
                  className="input text-xs"
                />
              </div>
            </div>

            <div className="flex justify-end gap-3 pt-2 border-t">
              <button type="button" onClick={onClose} className="btn btn-secondary">
                Cancelar
              </button>
              <button
                type="submit"
                disabled={saving || uploadingWm || uploadingLogoSrv}
                className="btn btn-primary flex items-center gap-2"
              >
                <Save className="w-4 h-4" />
                {saving ? 'Guardando...' : 'Guardar Plantilla'}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  )
}
