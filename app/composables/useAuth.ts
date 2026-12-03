import type { Player } from '~/types/game'

export const useAuth = () => {
  const player = useState<Player | null>('hh_player', () => null)
  const checked = useState<boolean>('hh_auth_checked', () => false)

  const fetchMe = async (force = false) => {
    if (checked.value && !force) return player.value
    try {
      const res = await api<{ player: Player | null }>('/auth/me')
      player.value = res.player
    } catch {
      player.value = null
    } finally {
      checked.value = true
    }
    return player.value
  }

  const login = async (identifier: string, password: string, remember: boolean) => {
    const res = await api<{ player: Player }>('/auth/login', { method: 'POST', body: { identifier, password, remember } })
    player.value = res.player
    checked.value = true
    return res.player
  }

  const register = async (form: { username: string; email: string; password: string; confirm_password: string }) => {
    const res = await api<{ player: Player }>('/auth/register', { method: 'POST', body: form })
    player.value = res.player
    checked.value = true
    return res.player
  }

  const logout = async () => {
    try {
      await api('/auth/logout', { method: 'POST' })
    } finally {
      player.value = null
      useState('hh_game').value = null
      await navigateTo('/login')
    }
  }

  return { player, checked, fetchMe, login, register, logout }
}
