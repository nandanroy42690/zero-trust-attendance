
    package com.zerotrust.attendance.navigation

    import androidx.compose.foundation.layout.Arrangement
    import androidx.compose.foundation.layout.Column
    import androidx.compose.foundation.layout.fillMaxSize
    import androidx.compose.foundation.layout.padding
    import androidx.compose.material3.Button
    import androidx.compose.material3.CircularProgressIndicator
    import androidx.compose.material3.MaterialTheme
    import androidx.compose.material3.Text
    import androidx.compose.runtime.Composable
    import androidx.compose.runtime.LaunchedEffect
    import androidx.compose.runtime.getValue
    import androidx.compose.runtime.mutableIntStateOf
    import androidx.compose.runtime.mutableStateOf
    import androidx.compose.runtime.remember
    import androidx.compose.runtime.rememberCoroutineScope
    import androidx.compose.runtime.setValue
    import androidx.compose.ui.Alignment
    import androidx.compose.ui.Modifier
    import androidx.compose.ui.unit.dp
    import androidx.navigation.compose.NavHost
    import androidx.navigation.compose.composable
    import androidx.navigation.compose.rememberNavController
    import com.google.firebase.auth.FirebaseAuth
    import com.google.firebase.auth.FirebaseUser
    import com.zerotrust.attendance.LoginScreen
    import com.zerotrust.attendance.data.BackendAuthClient
    import com.zerotrust.attendance.data.InstitutionMembership
    import com.zerotrust.attendance.screens.InstitutionSelectionScreen
    import com.zerotrust.attendance.ui.screens.AdminDashboard
    import com.zerotrust.attendance.ui.screens.StudentDashboard
    import com.zerotrust.attendance.ui.screens.TeacherDashboard
    import kotlinx.coroutines.Dispatchers
    import kotlinx.coroutines.launch
    import kotlinx.coroutines.suspendCancellableCoroutine
    import kotlinx.coroutines.withContext
    import kotlin.coroutines.resume
    import kotlin.coroutines.resumeWithException

    private suspend fun FirebaseUser.fetchIdToken(): String =
        suspendCancellableCoroutine { continuation ->
            getIdToken(true).addOnCompleteListener { task ->
                if (task.isSuccessful) {
                    val token = task.result?.token
                    if (token != null) {
                        continuation.resume(token)
                    } else {
                        continuation.resumeWithException(
                            IllegalStateException("Firebase did not return an ID token.")
                        )
                    }
                } else {
                    continuation.resumeWithException(
                        task.exception ?: IllegalStateException("Could not refresh your login.")
                    )
                }
            }
        }

    @Composable
    fun AppNavigation(modifier: Modifier = Modifier) {
        val navController = rememberNavController()
        val scope = rememberCoroutineScope()

        var idToken by remember { mutableStateOf<String?>(null) }
        var activeMembershipId by remember { mutableStateOf<String?>(null) }
        var memberships by remember {
            mutableStateOf(emptyList<InstitutionMembership>())
        }
        var isSelectingInstitution by remember { mutableStateOf(false) }
        var institutionError by remember { mutableStateOf<String?>(null) }

        var startupError by remember { mutableStateOf<String?>(null) }
        var retryStartup by remember { mutableIntStateOf(0) }

        fun navigateForRole(role: String) {
            val destination = when (role.uppercase()) {
                "STUDENT" -> "student"
                "TEACHER" -> "teacher"
                "ADMIN" -> "admin"
                else -> throw IllegalStateException(
                    "Your institution role is not supported."
                )
            }

            val currentRoute = navController.currentBackStackEntry
                ?.destination?.route

            navController.navigate(destination) {
                if (currentRoute != null) {
                    popUpTo(currentRoute) {
                        inclusive = true
                    }
                }
                launchSingleTop = true
            }
        }

        fun logout() {
            FirebaseAuth.getInstance().signOut()
            idToken = null
            activeMembershipId = null
            memberships = emptyList()
            institutionError = null
            startupError = null

            navController.navigate("login") {
                popUpTo(navController.graph.id) {
                    inclusive = true
                }
                launchSingleTop = true
            }
        }

        // Restore the Firebase session whenever the app starts.
        LaunchedEffect(retryStartup) {
            startupError = null

            val currentUser = FirebaseAuth.getInstance().currentUser

            if (currentUser == null) {
                navController.navigate("login") {
                    popUpTo("startup") { inclusive = true }
                    launchSingleTop = true
                }
                return@LaunchedEffect
            }

            try {
                val token = currentUser.fetchIdToken()
                idToken = token

                val resolvedMemberships = withContext(Dispatchers.IO) {
                    BackendAuthClient.getMemberships(token)
                }

                if (resolvedMemberships.isEmpty()) {
                    throw IllegalStateException(
                        "No active institution membership was found."
                    )
                }

                memberships = resolvedMemberships

                if (resolvedMemberships.size == 1) {
                    val membership = resolvedMemberships.single()
                    val selected = withContext(Dispatchers.IO) {
                        BackendAuthClient.selectInstitution(
                            token,
                            membership.id
                        )
                    }
                    activeMembershipId = membership.id
                    navigateForRole(selected.role)
                } else {
                    navController.navigate("institution") {
                        popUpTo("startup") { inclusive = true }
                        launchSingleTop = true
                    }
                }
            } catch (error: Exception) {
                // Do not sign out here. A temporary backend/network problem
                // should not destroy the user's Firebase session.
                startupError = error.message
                    ?: "Could not restore your session. Please try again."
            }
        }

        NavHost(
            navController = navController,
            startDestination = "startup",
            modifier = modifier
        ) {
            composable("startup") {
                Column(
                    modifier = Modifier
                        .fillMaxSize()
                        .padding(24.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.Center
                ) {
                    if (startupError == null) {
                        CircularProgressIndicator()
                        Text(
                            text = "Restoring your session...",
                            modifier = Modifier.padding(top = 16.dp),
                            color = MaterialTheme.colorScheme.onBackground
                        )
                    } else {
                        Text(
                            text = startupError ?: "",
                            color = MaterialTheme.colorScheme.error
                        )
                        Button(
                            onClick = { retryStartup++ },
                            modifier = Modifier.padding(top = 16.dp)
                        ) {
                            Text("Retry")
                        }
                        Button(
                            onClick = { logout() },
                            modifier = Modifier.padding(top = 8.dp)
                        ) {
                            Text("Sign out and go to Login")
                        }
                    }
                }
            }

            composable("login") {
                LoginScreen(
                    onSignIn = { token, finish ->
                        scope.launch {
                            try {
                                val resolvedMemberships = withContext(Dispatchers.IO) {
                                    BackendAuthClient.getMemberships(token)
                                }

                                if (resolvedMemberships.isEmpty()) {
                                    throw IllegalStateException(
                                        "No active institution membership was found."
                                    )
                                }

                                idToken = token
                                memberships = resolvedMemberships

                                if (resolvedMemberships.size == 1) {
                                    val membership = resolvedMemberships.single()
                                    val selected = withContext(Dispatchers.IO) {
                                        BackendAuthClient.selectInstitution(
                                            token,
                                            membership.id
                                        )
                                    }
                                    activeMembershipId = membership.id
                                    navigateForRole(selected.role)
                                } else {
                                    institutionError = null
                                    navController.navigate("institution")
                                }

                                finish(null)
                            } catch (error: Exception) {
                                // Keep Firebase signed in. The user can retry.
                                finish(
                                    error.message
                                        ?: "Could not verify your institution account."
                                )
                            }
                        }
                    }
                )
            }

            composable("institution") {
                InstitutionSelectionScreen(
                    memberships = memberships,
                    isLoading = isSelectingInstitution,
                    errorMessage = institutionError,
                    onSelect = { membership ->
                        val token = idToken

                        if (token != null) {
                            isSelectingInstitution = true
                            institutionError = null

                            scope.launch {
                                try {
                                    val selected = withContext(Dispatchers.IO) {
                                        BackendAuthClient.selectInstitution(
                                            token,
                                            membership.id
                                        )
                                    }
                                    activeMembershipId = membership.id
                                    navigateForRole(selected.role)
                                } catch (error: Exception) {
                                    institutionError = error.message
                                } finally {
                                    isSelectingInstitution = false
                                }
                            }
                        }
                    },
                    onSignOut = { logout() }
                )
            }

            composable("student") {
                val token = idToken
                val membershipId = activeMembershipId
                if (token != null && membershipId != null) {
                    StudentDashboard(token, membershipId, onLogout = { logout() })
                }
            }

            composable("teacher") {
                val token = idToken
                val membershipId = activeMembershipId
                if (token != null && membershipId != null) {
                    TeacherDashboard(token, membershipId, onLogout = { logout() })
                }
            }

            composable("admin") {
                AdminDashboard(onLogout = { logout() })
            }
        }
    }
