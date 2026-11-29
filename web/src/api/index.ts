import http from './http'

export interface UserInfo {
  id: number
  username: string
  full_name: string
  role: string
  role_label: string
}

export interface Department {
  id: number
  name: string
  code: string
  description?: string
  location?: string
  is_active: boolean
}

export interface Doctor {
  id: number
  user_id: number
  name: string
  department_id: number
  department_name: string
  title: string
  specialty?: string
  intro?: string
  reg_fee: number
}

export interface Schedule {
  id: number
  doctor_id: number
  doctor_name: string
  department_id: number
  department_name: string
  title: string
  work_date: string
  period: string
  total_slots: number
  booked_slots: number
  remaining: number
  status: string
  reg_fee: number
}

export interface Appointment {
  id: number
  appointment_no: string
  patient_name: string
  department_name: string
  doctor_name: string
  doctor_title: string
  visit_date: string
  period: string
  queue_no: number
  status: string
  status_label: string
  symptom?: string
  reg_fee: number
  bill_status?: string
}

export interface LabOrder {
  id: number
  order_no: string
  patient_id: number
  patient_name: string
  doctor_name: string
  department_name: string
  items: { name: string }[]
  status: string
  status_label: string
  created_at: string
}

export interface LabReport {
  id: number
  report_no: string
  patient_id: number
  patient_name: string
  doctor_name: string
  category: string
  items: { name: string; value: string; unit?: string; ref_range?: string; flag?: string }[]
  conclusion?: string
  status: string
  status_label: string
  ai_interpretation?: string
  created_at: string
}

export interface Prescription {
  id: number
  prescription_no: string
  patient_name: string
  doctor_name: string
  status: string
  status_label: string
  total_amount: number
  items: {
    drug_name: string
    spec: string
    quantity: number
    unit_price: number
    amount: number
    dosage?: string
    frequency?: string
    days?: number
  }[]
  created_at: string
}

export interface Bill {
  id: number
  bill_no: string
  patient_name: string
  category: string
  title: string
  amount: number
  status: string
  status_label: string
  created_at: string
  paid_at?: string
}

export const api = {
  login: (data: { username: string; password: string }) => http.post('/auth/login', data),
  register: (data: { username: string; password: string; full_name: string; phone?: string }) =>
    http.post('/auth/register', data),
  me: () => http.get('/auth/me'),
  roles: () => http.get('/auth/roles'),

  departments: (params?: Record<string, unknown>) => http.get('/departments', { params }),
  createDepartment: (data: unknown) => http.post('/departments', data),
  updateDepartment: (id: number, data: unknown) => http.put(`/departments/${id}`, data),
  doctors: (params?: Record<string, unknown>) => http.get('/doctors', { params }),
  createDoctor: (data: unknown) => http.post('/doctors', data),
  schedules: (params?: Record<string, unknown>) => http.get('/schedules', { params }),
  generateSchedules: (data: unknown) => http.post('/schedules/generate', data),
  setScheduleStatus: (id: number, status: string) => http.put(`/schedules/${id}/status`, { status }),

  book: (data: unknown) => http.post('/appointments', data),
  myAppointments: () => http.get('/appointments/mine'),
  cancelAppointment: (id: number) => http.post(`/appointments/${id}/cancel`),
  doctorQueue: (visit_date?: string) => http.get('/appointments/queue', { params: { visit_date } }),
  allAppointments: (params?: Record<string, unknown>) => http.get('/appointments', { params }),
  startConsult: (id: number) => http.post(`/appointments/${id}/start`),

  myProfile: () => http.get('/patient/profile'),
  updateProfile: (data: unknown) => http.put('/patient/profile', data),
  patientProfile: (userId: number) => http.get(`/patient/patients/${userId}/profile`),

  encounter: (id: number) => http.get(`/encounters/${id}`),
  encounterByAppointment: (id: number) => http.get(`/encounters/by-appointment/${id}`),
  saveEncounter: (id: number, data: unknown) => http.put(`/encounters/${id}`, data),
  submitEncounter: (id: number, data: unknown) => http.post(`/encounters/${id}/submit`, data),
  myEncounters: () => http.get('/encounters/mine'),

  createLabOrder: (data: unknown) => http.post('/lab/orders', data),
  labOrders: (status?: string) => http.get('/lab/orders', { params: { status } }),
  sampleOrder: (id: number) => http.post(`/lab/orders/${id}/sample`),
  ordersOfEncounter: (id: number) => http.get(`/lab/orders/by-encounter/${id}`),
  createReport: (data: unknown) => http.post('/lab/reports', data),
  reports: (params?: Record<string, unknown>) => http.get('/lab/reports', { params }),
  myReports: () => http.get('/lab/reports/mine'),
  reportDetail: (id: number) => http.get(`/lab/reports/${id}`),

  drugs: (keyword?: string) => http.get('/drugs', { params: { keyword } }),
  createDrug: (data: unknown) => http.post('/drugs', data),
  updateDrug: (id: number, data: unknown) => http.put(`/drugs/${id}`, data),
  createPrescription: (data: unknown) => http.post('/prescriptions', data),
  prescriptions: (params?: Record<string, unknown>) => http.get('/prescriptions', { params }),
  myPrescriptions: () => http.get('/prescriptions/mine'),
  dispense: (id: number) => http.post(`/prescriptions/${id}/dispense`),

  bills: (params?: Record<string, unknown>) => http.get('/bills', { params }),
  myBills: () => http.get('/bills/mine'),
  billSummary: (bill_date?: string) => http.get('/bills/summary', { params: { bill_date } }),
  payBill: (id: number) => http.post(`/bills/${id}/pay`),
  refundBill: (id: number) => http.post(`/bills/${id}/refund`),

  threads: () => http.get('/ai/threads'),
  createThread: (title: string) => http.post('/ai/threads', { title }),
  renameThread: (id: string, title: string) => http.patch(`/ai/threads/${id}`, { title }),
  deleteThread: (id: string) => http.delete(`/ai/threads/${id}`),

  knowledgeDocs: () => http.get('/knowledge'),
  createKnowledge: (data: unknown) => http.post('/knowledge', data),
  deleteKnowledge: (id: number) => http.delete(`/knowledge/${id}`),
  reindexKnowledge: (id: number) => http.post(`/knowledge/${id}/reindex`),
  searchKnowledge: (data: unknown) => http.post('/knowledge/search', data),

  monitorOverview: (stat_date?: string) => http.get('/monitor/overview', { params: { stat_date } }),
  aiLogs: (limit = 30) => http.get('/monitor/ai-logs', { params: { limit } }),
  ragLogs: (limit = 30) => http.get('/monitor/rag-logs', { params: { limit } }),

  users: (params?: Record<string, unknown>) => http.get('/auth/users', { params }),
  createStaff: (data: unknown) => http.post('/auth/staff', data),
  toggleUser: (id: number) => http.post(`/auth/users/${id}/toggle`)
}
