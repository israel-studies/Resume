/**
 * Session actions shared by every authenticated page controller.
 */

import { logoutAccount } from '../model/auth/authAndDashboardApi.model'
import { navigate } from './navigateToPath.controller'

export async function logoutAndGoToLogin() {
  await logoutAccount().catch(() => undefined)
  navigate('/login')
}
