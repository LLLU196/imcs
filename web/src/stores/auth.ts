import { defineStore } from 'pinia'
import { api, type UserInfo } from '@/api'

interface AuthState {
  token: string
  user: UserInfo | null
}

export const useAuthStore = defineStore('auth', {
  state: (): AuthState => ({
    token: localStorage.getItem('imcs_token') || '',
    user: JSON.parse(localStorage.getItem('imcs_user') || 'null') as UserInfo | null
  }),
  getters: {
    isLogin: (state) => Boolean(state.token),
    role: (state) => state.user?.role || '',
    displayName: (state) => state.user?.full_name || ''
  },
  actions: {
    async login(username: string, password: string) {
      const { data } = await api.login({ username, password })
      this.token = data.access_token
      this.user = data.user
      localStorage.setItem('imcs_token', this.token)
      localStorage.setItem('imcs_user', JSON.stringify(this.user))
    },
    async fetchMe() {
      const { data } = await api.me()
      this.user = data
      localStorage.setItem('imcs_user', JSON.stringify(data))
    },
    logout() {
      this.token = ''
      this.user = null
      localStorage.removeItem('imcs_token')
      localStorage.removeItem('imcs_user')
    }
  }
})
