package com.zerotrust.attendance.data

import com.zerotrust.attendance.BuildConfig
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.util.UUID

data class AttendanceCourse(val id: String, val name: String, val code: String)
data class ActiveAttendanceSession(
    val id: String,
    val courseName: String,
    val expiresAt: String,
)
data class CreatedAttendanceSession(
    val id: String,
    val courseId: String,
    val code: String,
    val expiresAt: String,
)
data class AttendanceRecord(
    val studentName: String,
    val studentEmail: String,
    val recordedAt: String,
)

object AttendanceApiClient {
    fun listCourses(token: String, membershipId: String): List<AttendanceCourse> {
        val response = request("attendance/courses", token, membershipId = membershipId)
        val items = response.getJSONArray("courses")
        return (0 until items.length()).map { index ->
            val item = items.getJSONObject(index)
            AttendanceCourse(item.getString("id"), item.getString("name"), item.getString("code"))
        }
    }

    fun createSession(
        token: String,
        membershipId: String,
        courseId: String,
        durationMinutes: Int,
    ): CreatedAttendanceSession {
        val body = JSONObject()
            .put("membership_id", membershipId)
            .put("course_id", courseId)
            .put("duration_minutes", durationMinutes)
        val item = request("attendance/sessions", token, "POST", body)
            .getJSONObject("session")
        return CreatedAttendanceSession(
            item.getString("id"), item.getString("course_id"),
            item.getString("code"), item.getString("expires_at"),
        )
    }

    fun listActiveSessions(token: String, membershipId: String): List<ActiveAttendanceSession> {
        val response = request("attendance/sessions/active", token, membershipId = membershipId)
        val items = response.getJSONArray("sessions")
        return (0 until items.length()).map { index ->
            val item = items.getJSONObject(index)
            ActiveAttendanceSession(
                item.getString("id"), item.getString("course_name"), item.getString("expires_at"),
            )
        }
    }

    fun submitAttendance(
        token: String,
        membershipId: String,
        sessionId: String,
        code: String,
    ) {
        val body = JSONObject()
            .put("membership_id", membershipId)
            .put("session_id", sessionId)
            .put("code", code)
            .put("device_id", UUID.randomUUID().toString())
        request("attendance/mark", token, "POST", body)
    }

    fun listRecords(
        token: String,
        membershipId: String,
        sessionId: String,
    ): List<AttendanceRecord> {
        val response = request(
            "attendance/sessions/$sessionId/records", token, membershipId = membershipId,
        )
        val items = response.getJSONArray("records")
        return (0 until items.length()).map { index ->
            val item = items.getJSONObject(index)
            AttendanceRecord(
                item.getString("student_name"),
                item.getString("student_email"),
                item.getString("recorded_at"),
            )
        }
    }

    private fun request(
        path: String,
        token: String,
        method: String = "GET",
        body: JSONObject? = null,
        membershipId: String? = null,
    ): JSONObject {
        val baseUrl = BuildConfig.BACKEND_BASE_URL.trimEnd('/')
        val connection = URL("$baseUrl/$path").openConnection() as HttpURLConnection
        try {
            connection.requestMethod = method
            connection.connectTimeout = 15_000
            connection.readTimeout = 15_000
            connection.setRequestProperty("Authorization", "Bearer $token")
            connection.setRequestProperty("Accept", "application/json")
            if (membershipId != null) {
                connection.setRequestProperty("X-Institution-Membership-ID", membershipId)
            }
            if (body != null) {
                connection.doOutput = true
                connection.setRequestProperty("Content-Type", "application/json")
                connection.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
            }
            val status = connection.responseCode
            val stream = if (status in 200..299) connection.inputStream else connection.errorStream
            val responseText = stream?.bufferedReader(Charsets.UTF_8)?.use { it.readText() }.orEmpty()
            val response = if (responseText.isBlank()) JSONObject() else JSONObject(responseText)
            if (status !in 200..299) {
                val message = response.optString("message")
                    .ifBlank { response.optString("error") }
                    .ifBlank { "Attendance request failed (HTTP $status)." }
                throw IllegalStateException(message)
            }
            return response
        } finally {
            connection.disconnect()
        }
    }
}
