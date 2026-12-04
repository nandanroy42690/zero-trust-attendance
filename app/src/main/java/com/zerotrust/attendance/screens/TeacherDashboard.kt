
package com.zerotrust.attendance.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.ui.text.input.KeyboardType
import com.zerotrust.attendance.data.AttendanceApiClient
import com.zerotrust.attendance.data.AttendanceCourse
import com.zerotrust.attendance.data.AttendanceRecord
import com.zerotrust.attendance.data.CreatedAttendanceSession
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

@Composable
fun TeacherDashboard(idToken: String, membershipId: String, onLogout: () -> Unit) {
    val colors = MaterialTheme.colorScheme
    var showCreateDialog by remember { mutableStateOf(false) }
    var showClassesDialog by remember { mutableStateOf(false) }
    var showRecordsDialog by remember { mutableStateOf(false) }
    var showLogoutDialog by remember { mutableStateOf(false) }
    var courses by remember { mutableStateOf<List<AttendanceCourse>>(emptyList()) }
    var selectedCourseId by remember { mutableStateOf("") }
    var durationText by remember { mutableStateOf("10") }
    var courseMenuExpanded by remember { mutableStateOf(false) }
    var lastSession by remember { mutableStateOf<CreatedAttendanceSession?>(null) }
    var records by remember { mutableStateOf<List<AttendanceRecord>>(emptyList()) }
    var isWorking by remember { mutableStateOf(false) }
    var statusMessage by remember { mutableStateOf("") }
    var showSessionCode by remember { mutableStateOf(false) }
    val scope = rememberCoroutineScope()

    LaunchedEffect(idToken, membershipId) {
        isWorking = true
        try {
            courses = withContext(Dispatchers.IO) {
                AttendanceApiClient.listCourses(idToken, membershipId)
            }
            if (selectedCourseId.isBlank()) selectedCourseId = courses.firstOrNull()?.id.orEmpty()
        } catch (error: Exception) {
            statusMessage = error.message ?: "Could not load your assigned classes."
        } finally {
            isWorking = false
        }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(colors.background)
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 22.dp, vertical = 24.dp)
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Text(
                "TEACHER PORTAL",
                fontSize = 12.sp,
                fontWeight = FontWeight.Bold,
                letterSpacing = 2.sp,
                color = colors.primary
            )

            TextButton(onClick = { showLogoutDialog = true }) {
                Text("Logout", color = colors.error)
            }
        }

        Spacer(Modifier.height(12.dp))

        Text(
            "Your Dashboard",
            fontSize = 29.sp,
            fontWeight = FontWeight.Bold,
            color = colors.onBackground
        )

        Spacer(Modifier.height(6.dp))

        Text(
            "Manage your classrooms and attendance.",
            fontSize = 14.sp,
            color = colors.onSurfaceVariant
        )

        Spacer(Modifier.height(26.dp))

        // Overview statistics
        Text(
            "OVERVIEW",
            fontSize = 12.sp,
            fontWeight = FontWeight.Bold,
            letterSpacing = 1.5.sp,
            color = colors.onSurfaceVariant
        )

        Spacer(Modifier.height(12.dp))

        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            TeacherStatCard(
                title = "Latest Session",
                value = if (lastSession == null) "None" else "Active",
                symbol = "●",
                accent = Color(0xFF159B7B),
                modifier = Modifier.weight(1f)
            )

            TeacherStatCard(
                title = "Students checked in",
                value = if (lastSession == null) "—" else records.size.toString(),
                symbol = "♟",
                accent = Color(0xFF5278F5),
                modifier = Modifier.weight(1f)
            )
        }

        Spacer(Modifier.height(28.dp))

        // Main action
        Text(
            "CLASSROOM MANAGEMENT",
            fontSize = 12.sp,
            fontWeight = FontWeight.Bold,
            letterSpacing = 1.5.sp,
            color = colors.onSurfaceVariant
        )

        Spacer(Modifier.height(12.dp))

        Card(
            modifier = Modifier.fillMaxWidth(),
            shape = RoundedCornerShape(22.dp),
            colors = CardDefaults.cardColors(
                containerColor = colors.primary
            ),
            elevation = CardDefaults.cardElevation(3.dp)
        ) {
            Column(Modifier.padding(20.dp)) {
                Text("＋", fontSize = 30.sp, color = colors.onPrimary)

                Spacer(Modifier.height(12.dp))

                Text(
                    "Create Attendance Session",
                    fontSize = 19.sp,
                    fontWeight = FontWeight.Bold,
                    color = colors.onPrimary
                )

                Spacer(Modifier.height(6.dp))

                Text(
                    "Start a classroom attendance session using a secure code.",
                    fontSize = 13.sp,
                    lineHeight = 19.sp,
                    color = colors.onPrimary.copy(alpha = 0.85f)
                )

                Spacer(Modifier.height(18.dp))

                Button(
                    onClick = {
                        statusMessage = ""
                        showCreateDialog = true
                    },
                    colors = ButtonDefaults.buttonColors(
                        containerColor = colors.surface,
                        contentColor = colors.primary
                    ),
                    shape = RoundedCornerShape(12.dp)
                ) {
                    Text(
                        "Create Session",
                        fontWeight = FontWeight.Bold
                    )
                }
            }
        }

        Spacer(Modifier.height(24.dp))

        // Quick access
        Text(
            "QUICK ACCESS",
            fontSize = 12.sp,
            fontWeight = FontWeight.Bold,
            letterSpacing = 1.5.sp,
            color = colors.onSurfaceVariant
        )

        Spacer(Modifier.height(12.dp))

        TeacherActionCard(
            title = "My Assigned Classes",
            description = "View your classes and student lists",
            symbol = "▤",
            accent = Color(0xFF5278F5),
            onClick = { showClassesDialog = true }
        )

        Spacer(Modifier.height(12.dp))

        TeacherActionCard(
            title = "Attendance Records",
            description = "Review previous attendance reports",
            symbol = "▥",
            accent = Color(0xFF159B7B),
            onClick = { showRecordsDialog = true }
        )

        Spacer(Modifier.height(24.dp))

        // Current session status
        Text(
            "SESSION STATUS",
            fontSize = 12.sp,
            fontWeight = FontWeight.Bold,
            letterSpacing = 1.5.sp,
            color = colors.onSurfaceVariant
        )

        Spacer(Modifier.height(12.dp))

        Card(
            modifier = Modifier.fillMaxWidth(),
            shape = RoundedCornerShape(18.dp),
            colors = CardDefaults.cardColors(
                containerColor = colors.surface
            ),
            elevation = CardDefaults.cardElevation(1.dp)
        ) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(18.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Box(
                    modifier = Modifier
                        .size(42.dp)
                        .background(
                            colors.surfaceVariant.copy(alpha = 0.55f),
                            RoundedCornerShape(13.dp)
                        ),
                    contentAlignment = Alignment.Center
                ) {
                    Text("◷", fontSize = 22.sp, color = colors.onSurfaceVariant)
                }

                Spacer(Modifier.width(14.dp))

                Column {
                    Text(
                        if (lastSession == null) "No active sessions" else "Session code: ${lastSession?.code}",
                        fontWeight = FontWeight.SemiBold,
                        fontSize = 15.sp,
                        color = colors.onSurface
                    )
                    Spacer(Modifier.height(4.dp))
                    Text(
                        if (lastSession == null) "Create a session for an assigned class to get started." else "Share this code with students. It expires at ${lastSession?.expiresAt}.",
                        fontSize = 12.sp,
                        color = colors.onSurfaceVariant
                    )
                }
            }
        }

        Spacer(Modifier.height(30.dp))

        HorizontalDivider(color = colors.outlineVariant.copy(alpha = 0.5f))

        Spacer(Modifier.height(16.dp))

        Text(
            "ZERO TRUST CLASSROOM ATTENDANCE",
            modifier = Modifier.fillMaxWidth(),
            textAlign = androidx.compose.ui.text.style.TextAlign.Center,
            fontSize = 10.sp,
            letterSpacing = 1.3.sp,
            color = colors.onSurfaceVariant
        )

        Spacer(Modifier.height(12.dp))
    }

    // Session creation calls the backend and displays its one-time code.
    if (showCreateDialog) {
        AlertDialog(
            onDismissRequest = { showCreateDialog = false },
            title = { Text("Create Attendance Session") },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    if (courses.isEmpty()) {
                        Text("No class is assigned to your account yet. Ask your college administrator to add a course and assign you as its teacher.")
                    } else {
                        Box {
                            OutlinedButton(onClick = { courseMenuExpanded = true }) {
                                Text(courses.firstOrNull { it.id == selectedCourseId }?.name ?: "Choose a class")
                            }
                            DropdownMenu(
                                expanded = courseMenuExpanded,
                                onDismissRequest = { courseMenuExpanded = false },
                            ) {
                                courses.forEach { course ->
                                    DropdownMenuItem(
                                        text = { Text(course.name) },
                                        onClick = {
                                            selectedCourseId = course.id
                                            courseMenuExpanded = false
                                        },
                                    )
                                }
                            }
                        }
                        OutlinedTextField(
                            value = durationText,
                            onValueChange = { durationText = it.filter(Char::isDigit).take(3) },
                            label = { Text("Duration (minutes, 1–120)") },
                            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                            singleLine = true,
                        )
                    }
                    if (statusMessage.isNotBlank()) {
                        Text(statusMessage, color = MaterialTheme.colorScheme.error)
                    }
                }
            },
            confirmButton = {
                Button(
                    enabled = courses.isNotEmpty() && !isWorking,
                    onClick = {
                        val duration = durationText.toIntOrNull()
                        if (duration == null || duration !in 1..120) {
                            statusMessage = "Enter a duration from 1 to 120 minutes."
                        } else {
                            scope.launch {
                                isWorking = true
                                statusMessage = ""
                                try {
                                    lastSession = withContext(Dispatchers.IO) {
                                        AttendanceApiClient.createSession(
                                            idToken, membershipId, selectedCourseId, duration,
                                        )
                                    }
                                    showCreateDialog = false
                                    showSessionCode = true
                                } catch (error: Exception) {
                                    statusMessage = error.message ?: "Could not create the session."
                                } finally {
                                    isWorking = false
                                }
                            }
                        }
                    },
                ) {
                    if (isWorking) CircularProgressIndicator(modifier = Modifier.size(18.dp))
                    else Text("Start session")
                }
            },
            dismissButton = {
                TextButton(onClick = { showCreateDialog = false }) { Text("Cancel") }
            }
        )
    }

    if (showSessionCode && lastSession != null) {
        AlertDialog(
            onDismissRequest = { showSessionCode = false },
            title = { Text("Share this attendance code") },
            text = {
                Column {
                    Text(courses.firstOrNull { it.id == lastSession?.courseId }?.name.orEmpty())
                    Spacer(Modifier.height(8.dp))
                    Text(
                        lastSession?.code.orEmpty(),
                        fontSize = 36.sp,
                        fontWeight = FontWeight.Bold,
                        color = MaterialTheme.colorScheme.primary,
                    )
                    Text("Expires: ${formatSessionExpiry(lastSession?.expiresAt.orEmpty())}")
                }
            },
            confirmButton = {
                TextButton(onClick = { showSessionCode = false }) { Text("Done") }
            },
        )
    }

    if (showClassesDialog) {
        AlertDialog(
            onDismissRequest = { showClassesDialog = false },
            title = { Text("Assigned Classes") },
            text = {
                if (courses.isEmpty()) Text("No courses are assigned to you yet.")
                else Column { courses.forEach { Text("${it.name} (${it.code})") } }
            },
            confirmButton = {
                TextButton(onClick = { showClassesDialog = false }) {
                    Text("OK")
                }
            }
        )
    }

    if (showRecordsDialog) {
        AlertDialog(
            onDismissRequest = { showRecordsDialog = false },
            title = { Text("Attendance Records") },
            text = {
                Column {
                    if (lastSession == null) {
                        Text("Create a session first to view attendance records.")
                    } else if (records.isEmpty()) {
                        Text("No students have checked in for the latest session yet.")
                    } else {
                        records.forEach { record ->
                            Text("${record.studentName} · ${record.studentEmail}")
                        }
                    }
                    if (statusMessage.isNotBlank()) Text(statusMessage, color = MaterialTheme.colorScheme.error)
                }
            },
            confirmButton = {
                Row {
                    if (lastSession != null) {
                        TextButton(
                            enabled = !isWorking,
                            onClick = {
                                scope.launch {
                                    isWorking = true
                                    try {
                                        records = withContext(Dispatchers.IO) {
                                            AttendanceApiClient.listRecords(
                                                idToken, membershipId, lastSession!!.id,
                                            )
                                        }
                                        statusMessage = ""
                                    } catch (error: Exception) {
                                        statusMessage = error.message ?: "Could not refresh attendance records."
                                    } finally {
                                        isWorking = false
                                    }
                                }
                            },
                        ) { Text("Refresh") }
                    }
                    TextButton(onClick = { showRecordsDialog = false }) { Text("Done") }
                }
            }
        )
    }

    if (showLogoutDialog) {
        AlertDialog(
            onDismissRequest = { showLogoutDialog = false },
            title = {
                Text("Confirm Logout")
            },
            text = {
                Text("Are you sure you want to log out?")
            },
            confirmButton = {
                TextButton(
                    onClick = {
                        showLogoutDialog = false
                        onLogout()
                    }
                ) {
                    Text("Logout", color = colors.error)
                }
            },
            dismissButton = {
                TextButton(
                    onClick = {
                        showLogoutDialog = false
                    }
                ) {
                    Text("Cancel")
                }
            }
        )
    }
}

private fun formatSessionExpiry(value: String): String = try {
    java.time.format.DateTimeFormatter.ofPattern("h:mm a")
        .withZone(java.time.ZoneId.systemDefault())
        .format(java.time.Instant.parse(value))
} catch (_: Exception) {
    value
}

@Composable
private fun TeacherStatCard(
    title: String,
    value: String,
    symbol: String,
    accent: Color,
    modifier: Modifier = Modifier
) {
    val colors = MaterialTheme.colorScheme

    Card(
        modifier = modifier,
        shape = RoundedCornerShape(18.dp),
        colors = CardDefaults.cardColors(
            containerColor = colors.surface
        ),
        elevation = CardDefaults.cardElevation(2.dp)
    ) {
        Column(Modifier.padding(16.dp)) {
            Box(
                modifier = Modifier
                    .size(38.dp)
                    .background(
                        accent.copy(alpha = 0.13f),
                        RoundedCornerShape(12.dp)
                    ),
                contentAlignment = Alignment.Center
            ) {
                Text(
                    symbol,
                    fontSize = 20.sp,
                    color = accent
                )
            }

            Spacer(Modifier.height(16.dp))

            Text(
                value,
                fontSize = 25.sp,
                fontWeight = FontWeight.Bold,
                color = colors.onSurface
            )

            Spacer(Modifier.height(4.dp))

            Text(
                title,
                fontSize = 12.sp,
                color = colors.onSurfaceVariant
            )
        }
    }
}

@Composable
private fun TeacherActionCard(
    title: String,
    description: String,
    symbol: String,
    accent: Color,
    onClick: () -> Unit
) {
    val colors = MaterialTheme.colorScheme

    Card(
        onClick = onClick,
        modifier = Modifier
            .fillMaxWidth()
            .border(
                1.dp,
                colors.outlineVariant.copy(alpha = 0.5f),
                RoundedCornerShape(18.dp)
            ),
        shape = RoundedCornerShape(18.dp),
        colors = CardDefaults.cardColors(
            containerColor = colors.surface
        ),
        elevation = CardDefaults.cardElevation(1.dp)
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(17.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Box(
                modifier = Modifier
                    .size(48.dp)
                    .background(
                        accent.copy(alpha = 0.12f),
                        RoundedCornerShape(14.dp)
                    ),
                contentAlignment = Alignment.Center
            ) {
                Text(symbol, fontSize = 22.sp, color = accent)
            }

            Spacer(Modifier.width(15.dp))

            Column(Modifier.weight(1f)) {
                Text(
                    title,
                    fontSize = 15.sp,
                    fontWeight = FontWeight.Bold,
                    color = colors.onSurface
                )

                Spacer(Modifier.height(4.dp))

                Text(
                    description,
                    fontSize = 12.sp,
                    color = colors.onSurfaceVariant
                )
            }

            Text(
                "›",
                fontSize = 28.sp,
                color = accent
            )
        }
    }
}
