package com.zerotrust.attendance.navigation

import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import com.google.firebase.auth.FirebaseAuth
import com.zerotrust.attendance.LoginScreen
import com.zerotrust.attendance.data.BackendAuthClient
import com.zerotrust.attendance.data.InstitutionMembership
import com.zerotrust.attendance.screens.AdminDashboard
import com.zerotrust.attendance.screens.InstitutionSelectionScreen
import com.zerotrust.attendance.screens.StudentDashboard
import com.zerotrust.attendance.screens.TeacherDashboard
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

@Composable
fun AppNavigation(modifier: Modifier = Modifier) {
    val navController = rememberNavController()
    val scope = rememberCoroutineScope()
    var idToken by remember { mutableStateOf<String?>(null) }
    var memberships by remember { mutableStateOf(emptyList<InstitutionMembership>()) }
    var isSelectingInstitution by remember { mutableStateOf(false) }
    var institutionError by remember { mutableStateOf<String?>(null) }

    fun navigateForRole(role: String) {
        val destination = when (role.uppercase()) {
            "STUDENT" -> "student"
            "TEACHER" -> "teacher"
            "ADMIN" -> "admin"
            else -> throw IllegalStateException("Your institution role is not supported.")
        }
        navController.navigate(destination) {
            popUpTo("login") { inclusive = true }
        }
    }

    NavHost(
        navController = navController,
        startDestination = "login",
        modifier = modifier,
    ) {
        composable("login") {
            LoginScreen(
                onSignIn = { token, finish ->
                    scope.launch {
                        try {
                            val resolvedMemberships = withContext(Dispatchers.IO) {
                                BackendAuthClient.getMemberships(token)
                            }
                            if (resolvedMemberships.isEmpty()) {
                                throw IllegalStateException("No active institution membership was found.")
                            }
                            idToken = token
                            memberships = resolvedMemberships
                            if (resolvedMemberships.size == 1) {
                                val selected = withContext(Dispatchers.IO) {
                                    BackendAuthClient.selectInstitution(
                                        token,
                                        resolvedMemberships.single().id,
                                    )
                                }
                                navigateForRole(selected.role)
                            } else {
                                institutionError = null
                                navController.navigate("institution")
                            }
                            finish(null)
                        } catch (error: Exception) {
                            FirebaseAuth.getInstance().signOut()
                            idToken = null
                            memberships = emptyList()
                            finish(error.message ?: "Could not verify your institution account.")
                        }
                    }
                },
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
                                    BackendAuthClient.selectInstitution(token, membership.id)
                                }
                                navigateForRole(selected.role)
                            } catch (error: Exception) {
                                institutionError = error.message
                            } finally {
                                isSelectingInstitution = false
                            }
                        }
                    }
                },
                onSignOut = {
                    FirebaseAuth.getInstance().signOut()
                    idToken = null
                    memberships = emptyList()
                    navController.navigate("login") {
                        popUpTo("institution") { inclusive = true }
                    }
                },
            )
        }

        composable("student") { StudentDashboard() }
        composable("teacher") { TeacherDashboard() }
        composable("admin") { AdminDashboard() }
    }
}
