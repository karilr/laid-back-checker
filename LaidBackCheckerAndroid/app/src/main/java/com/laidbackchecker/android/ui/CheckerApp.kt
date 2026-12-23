package com.laidbackchecker.android.ui

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.outlined.ArrowBack
import androidx.compose.material.icons.outlined.MoreVert
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

object Palette {
    val Background = Color(0xFF171C18)
    val Surface = Color(0xFF222A23)
    val Surface2 = Color(0xFF293129)
    val Border = Color(0xFF39443A)
    val Cream = Color(0xFFE8E9DF)
    val Muted = Color(0xFFAEB5A8)
    val Olive = Color(0xFFAAB69B)
    val OliveDeep = Color(0xFF89966A)
}

private data class AssessmentInput(
    val comfort: String = "-5",
    val limit: String = "-12",
    val extreme: String = "-32",
    val padR: String = "4.5",
    val minTemp: String = "-18",
    val avgTemp: String = "-12",
    val wind: String = "6",
    val gust: String = "10",
    val humidity: String = "70",
    val shelter: String = "일반 텐트",
    val ground: String = "건조",
    val sensitivity: String = "보통"
)

@Composable
fun CheckerApp() {
    var input by remember { mutableStateOf(AssessmentInput()) }
    var showResult by remember { mutableStateOf(false) }
    var showEngineNotice by remember { mutableStateOf(false) }

    Column(Modifier.fillMaxSize()) {
        AppHeader(showResult) { showResult = false }
        if (showResult) {
            ResultScreen(onEdit = { showResult = false })
        } else {
            InputScreen(
                input = input,
                onChange = { input = it },
                onEvaluate = { showEngineNotice = true }
            )
        }
    }
    if (showEngineNotice) {
        AlertDialog(
            onDismissRequest = { showEngineNotice = false },
            containerColor = Palette.Surface,
            title = { Text("엔진 연결 전 미리보기", color = Palette.Cream) },
            text = { Text("현재 프로젝트는 Android UI 기반 단계입니다. SWP v2.5 계산 로직 이식과 PC 결과 대조 테스트가 완료되기 전에는 실제 평가 결과를 생성하지 않습니다.", color = Palette.Muted) },
            confirmButton = { TextButton(onClick = { showEngineNotice = false; showResult = true }) { Text("목업 결과 보기") } },
            dismissButton = { TextButton(onClick = { showEngineNotice = false }) { Text("닫기") } }
        )
    }
}

@Composable
private fun AppHeader(result: Boolean, onBack: () -> Unit) {
    Column(Modifier.fillMaxWidth().background(Palette.Background)) {
        Row(
            Modifier.fillMaxWidth().padding(start = 20.dp, end = 12.dp, top = 12.dp, bottom = 10.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            if (result) IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Outlined.ArrowBack, null, tint = Palette.Cream) }
            Column(Modifier.weight(1f)) {
                Text("△  Laid-back Checker", color = Palette.Cream, fontSize = 19.sp, fontWeight = FontWeight.SemiBold)
                Text("SWP  /  BACKPACKING TOOLKIT", color = Palette.Muted, fontSize = 10.sp, letterSpacing = 1.3.sp)
            }
            IconButton(onClick = {}) { Icon(Icons.Outlined.MoreVert, null, tint = Palette.Cream) }
        }
        // Quiet mountain-ridge motif, deliberately low contrast to match desktop branding.
        Box(Modifier.fillMaxWidth().height(1.dp).background(Palette.Border))
    }
}

@Composable
private fun InputScreen(input: AssessmentInput, onChange: (AssessmentInput) -> Unit, onEvaluate: () -> Unit) {
    BoxWithConstraints(Modifier.fillMaxSize()) {
        val wide = maxWidth >= 600.dp
        Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(horizontal = if (wide) 28.dp else 20.dp, vertical = 18.dp)) {
            Text("혹한기 시뮬레이터", color = Palette.Cream, fontSize = 25.sp, fontWeight = FontWeight.Bold)
            Text("장비와 야간 환경을 입력하세요.", color = Palette.Muted, fontSize = 13.sp, modifier = Modifier.padding(top = 4.dp, bottom = 22.dp))

            if (wide) {
                Row(horizontalArrangement = Arrangement.spacedBy(24.dp)) {
                    Column(Modifier.weight(1f)) {
                        GearSection(input, onChange)
                        Spacer(Modifier.height(22.dp))
                        PersonalSection(input, onChange)
                    }
                    Column(Modifier.weight(1f)) { EnvironmentSection(input, onChange) }
                }
            } else {
                GearSection(input, onChange)
                Spacer(Modifier.height(22.dp))
                EnvironmentSection(input, onChange)
                Spacer(Modifier.height(22.dp))
                PersonalSection(input, onChange)
            }
            Spacer(Modifier.height(26.dp))
            Button(
                onClick = onEvaluate,
                modifier = Modifier.fillMaxWidth().height(54.dp),
                shape = RoundedCornerShape(12.dp),
                colors = ButtonDefaults.buttonColors(containerColor = Palette.OliveDeep, contentColor = Palette.Background)
            ) { Text("평가하기", fontSize = 16.sp, fontWeight = FontWeight.Bold) }
            Text("SWP v2.5 · 참고용 평가", color = Palette.Muted, fontSize = 11.sp, modifier = Modifier.align(Alignment.CenterHorizontally).padding(top = 12.dp, bottom = 18.dp))
        }
    }
}

@Composable
private fun SectionTitle(title: String, note: String? = null) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        Text(title, color = Palette.Cream, fontSize = 16.sp, fontWeight = FontWeight.SemiBold)
        if (note != null) Text("  $note", color = Palette.Muted, fontSize = 11.sp)
    }
    Spacer(Modifier.height(12.dp))
}

@Composable
private fun Field(label: String, value: String, suffix: String = "", onValue: (String) -> Unit, modifier: Modifier = Modifier) {
    Column(modifier) {
        Text(label, color = Palette.Muted, fontSize = 12.sp, modifier = Modifier.padding(bottom = 6.dp))
        OutlinedTextField(
            value = value,
            onValueChange = onValue,
            modifier = Modifier.fillMaxWidth(),
            singleLine = true,
            suffix = { if (suffix.isNotEmpty()) Text(suffix, color = Palette.Muted) },
            shape = RoundedCornerShape(9.dp),
            colors = OutlinedTextFieldDefaults.colors(
                focusedTextColor = Palette.Cream, unfocusedTextColor = Palette.Cream,
                focusedBorderColor = Palette.OliveDeep, unfocusedBorderColor = Palette.Border,
                cursorColor = Palette.Olive, focusedContainerColor = Palette.Surface,
                unfocusedContainerColor = Palette.Surface
            )
        )
    }
}

@Composable
private fun GearSection(v: AssessmentInput, change: (AssessmentInput) -> Unit) {
    SectionTitle("수면 장비", "ISO 23537 / ASTM F3340")
    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        Field("Comfort", v.comfort, "°C", { change(v.copy(comfort = it)) }, Modifier.weight(1f))
        Field("Limit", v.limit, "°C", { change(v.copy(limit = it)) }, Modifier.weight(1f))
        Field("Extreme", v.extreme, "°C", { change(v.copy(extreme = it)) }, Modifier.weight(1f))
    }
    Spacer(Modifier.height(12.dp))
    Field("매트 R-value", v.padR, "R", { change(v.copy(padR = it)) })
}

@Composable
private fun EnvironmentSection(v: AssessmentInput, change: (AssessmentInput) -> Unit) {
    SectionTitle("환경 조건", "예상")
    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        Field("최저기온", v.minTemp, "°C", { change(v.copy(minTemp = it)) }, Modifier.weight(1f))
        Field("평균기온", v.avgTemp, "°C", { change(v.copy(avgTemp = it)) }, Modifier.weight(1f))
    }
    Spacer(Modifier.height(12.dp))
    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        Field("평균 풍속", v.wind, "m/s", { change(v.copy(wind = it)) }, Modifier.weight(1f))
        Field("순간 최대 풍속", v.gust, "m/s", { change(v.copy(gust = it)) }, Modifier.weight(1f))
    }
    Spacer(Modifier.height(12.dp))
    Field("상대습도", v.humidity, "%", { change(v.copy(humidity = it)) })
    Spacer(Modifier.height(12.dp))
    ChoiceField("쉘터", v.shelter, listOf("일반 텐트", "싱글월 텐트", "타프 / 개방", "실내 / 대피소")) { change(v.copy(shelter = it)) }
    Spacer(Modifier.height(12.dp))
    ChoiceField("지면 상태", v.ground, listOf("건조", "습함", "눈 / 얼음")) { change(v.copy(ground = it)) }
}

@Composable
private fun PersonalSection(v: AssessmentInput, change: (AssessmentInput) -> Unit) {
    SectionTitle("개인 조건", "선택")
    Text("추위 민감도", color = Palette.Muted, fontSize = 12.sp)
    Spacer(Modifier.height(7.dp))
    SingleChoice(v.sensitivity, listOf("둔감", "보통", "민감")) { change(v.copy(sensitivity = it)) }
}

@Composable
private fun ChoiceField(label: String, value: String, options: List<String>, onSelect: (String) -> Unit) {
    var expanded by remember { mutableStateOf(false) }
    Column {
        Text(label, color = Palette.Muted, fontSize = 12.sp, modifier = Modifier.padding(bottom = 6.dp))
        Box {
            OutlinedButton(onClick = { expanded = true }, modifier = Modifier.fillMaxWidth(), shape = RoundedCornerShape(9.dp), border = BorderStroke(1.dp, Palette.Border), contentPadding = PaddingValues(horizontal = 14.dp, vertical = 13.dp)) {
                Text(value, color = Palette.Cream, modifier = Modifier.weight(1f))
                Text("⌄", color = Palette.Muted)
            }
            DropdownMenu(expanded = expanded, onDismissRequest = { expanded = false }, modifier = Modifier.background(Palette.Surface)) {
                options.forEach { option -> DropdownMenuItem(text = { Text(option, color = Palette.Cream) }, onClick = { onSelect(option); expanded = false }) }
            }
        }
    }
}

@Composable
private fun SingleChoice(selected: String, options: List<String>, onSelect: (String) -> Unit) {
    Row(Modifier.fillMaxWidth().background(Palette.Surface, RoundedCornerShape(10.dp)).padding(4.dp), horizontalArrangement = Arrangement.spacedBy(4.dp)) {
        options.forEach { option ->
            val active = selected == option
            TextButton(onClick = { onSelect(option) }, modifier = Modifier.weight(1f), colors = ButtonDefaults.textButtonColors(containerColor = if (active) Palette.OliveDeep else Color.Transparent, contentColor = if (active) Palette.Background else Palette.Cream), shape = RoundedCornerShape(7.dp)) { Text(option, fontSize = 13.sp) }
        }
    }
}

@Composable
private fun ResultScreen(onEdit: () -> Unit) {
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(horizontal = 22.dp, vertical = 24.dp)) {
        Text("평가 결과", color = Palette.Muted, fontSize = 12.sp, letterSpacing = 1.sp)
        Spacer(Modifier.height(22.dp))
        Row(verticalAlignment = Alignment.CenterVertically) {
            Box(Modifier.width(4.dp).height(68.dp).background(Palette.OliveDeep, RoundedCornerShape(4.dp)))
            Spacer(Modifier.width(16.dp))
            Column {
                Text("미리보기", color = Palette.Olive, fontSize = 11.sp)
                Text("SWP 결과 화면", color = Palette.Cream, fontSize = 27.sp, fontWeight = FontWeight.Bold)
                Text("실제 엔진 연결 전 UI 확인용", color = Palette.Muted, fontSize = 13.sp)
            }
        }
        Spacer(Modifier.height(30.dp))
        HorizontalDivider(color = Palette.Border)
        ResultRow("침낭", "계산 결과 연결 대기")
        ResultRow("매트", "계산 결과 연결 대기")
        ResultRow("환경", "진단 결과 연결 대기")
        HorizontalDivider(color = Palette.Border)
        Spacer(Modifier.height(18.dp))
        Text("참고", color = Palette.Cream, fontWeight = FontWeight.SemiBold)
        Text("SWP v2.5의 실제 판정과 경고를 그대로 이식하고 PC 결과와 대조하기 전까지는 적합 등급이나 보온 여유도를 임의로 표시하지 않습니다.", color = Palette.Muted, fontSize = 13.sp, lineHeight = 20.sp, modifier = Modifier.padding(top = 8.dp))
        Spacer(Modifier.weight(1f))
        OutlinedButton(onClick = onEdit, modifier = Modifier.fillMaxWidth().height(52.dp), border = BorderStroke(1.dp, Palette.OliveDeep), shape = RoundedCornerShape(10.dp)) { Text("조건 수정", color = Palette.Cream) }
    }
}

@Composable
private fun ResultRow(label: String, value: String) {
    Row(Modifier.fillMaxWidth().padding(vertical = 17.dp), verticalAlignment = Alignment.CenterVertically) {
        Text(label, color = Palette.Cream, fontWeight = FontWeight.SemiBold, modifier = Modifier.weight(1f))
        Text(value, color = Palette.Muted, fontSize = 12.sp)
    }
    HorizontalDivider(color = Palette.Border)
}
