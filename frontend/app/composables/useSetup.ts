// First-run settings: the player's OpenAI key and optional e-mail.
// The browser sends secrets to the local backend once; it never gets them back.
import type { SetupStatus } from '~/types/game'

export const useSetup = () => {
  const status = useState<SetupStatus | null>('hh_setup_status', () => null)
  const open = useState<boolean>('hh_setup_open', () => false)
  const reason = useState<string | null>('hh_setup_reason', () => null)

  const fetchStatus = async () => {
    try {
      status.value = await api<SetupStatus>('/setup/status')
    } catch {
      status.value = null
    }
    return status.value
  }

  // Before the login page: no key yet means the pop-up opens and cannot be dismissed.
  const ensureConfigured = async () => {
    const s = await fetchStatus()
    if (s && !s.configured) {
      reason.value = null
      open.value = true
    } else if (s?.problem) {
      reason.value = s.problem
      open.value = true
    }
  }

  const openSettings = (why: string | null = null) => {
    reason.value = why
    open.value = true
  }

  const required = computed(() => !!status.value && !status.value.configured)

  return { status, open, reason, required, fetchStatus, ensureConfigured, openSettings }
}
