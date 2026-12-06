"""API 数据模型(Pydantic)。"""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

Severity = Literal["high", "medium", "low"]


class TestCase(BaseModel):
    stdin: str = Field(default="", description="标准输入(一次性喂给程序)")
    expected: str = Field(default="", description="期望的标准输出(自动 trim 对比)")


class AssignmentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=100, description="作业名称")
    note: Optional[str] = Field(default=None, max_length=2000, description="作业要求/说明")
    tests: list[TestCase] = Field(default_factory=list, description="教师预置真机测试用例(仅 Python)")


class ReviewRequest(BaseModel):
    code: str = Field(min_length=10, max_length=60_000, description="待评审源代码")
    filename: Optional[str] = Field(default=None, description="文件名(辅助语言识别)")
    title: Optional[str] = Field(default=None, max_length=100, description="作业/项目名称(关联作业时可省略)")
    note: Optional[str] = Field(default=None, max_length=2000, description="作业要求等补充说明")
    student: Optional[str] = Field(default=None, max_length=50, description="提交人姓名/学号(用于班级看板与查重)")
    assignment_id: Optional[int] = Field(default=None, description="关联的教师作业 id(预置用例将作为权威用例)")
    blind: bool = Field(default=False, description="无执行证据对照模式:评审不使用真机执行证据,用于一致性对照实验")
    input_meta: Optional[dict] = Field(default=None, description="提交过程行为锚点:{paste_chars, type_chars, edit_seconds}(学术诚信参考)")
    tests: list[TestCase] = Field(default_factory=list, description="真机测试用例(当前仅支持 Python;关联作业时以教师预置为准)")


class Issue(BaseModel):
    line_start: int = 0
    line_end: int = 0
    severity: Severity = "medium"
    type: str = "bug"
    message: str = ""
    suggestion: str = ""


class Dimension(BaseModel):
    key: str
    name: str
    score: int
    comment: str = ""


class ReviewResult(BaseModel):
    overall: int
    verdict: str = ""
    summary: str = ""
    dimensions: list[Dimension] = []
    issues: list[Issue] = []
    highlights: list[str] = []
    suggestions: list[str] = []
    conflicts: list[dict] = []      # EAR 证据分歧标记(人工复核线索)
    integrity: list[dict] = []      # 学术诚信参考(过程行为锚点,教师参考)


class ReviewRecord(BaseModel):
    id: int
    created_at: str
    title: Optional[str] = None
    filename: Optional[str] = None
    student: Optional[str] = None
    assignment_id: Optional[int] = None
    blind: bool = False
    language: str
    language_display: str
    overall: int
    verdict: str
    summary: str
    issue_count: int = 0
    model: str
    mode: str  # api / mock
    elapsed_ms: int = 0
    result: Optional[ReviewResult] = None
    code: Optional[str] = None
    metrics: Optional[dict] = None
    tests: Optional[list[dict]] = None
    test_result: Optional[dict] = None


class CoachRequest(BaseModel):
    issue_index: int = Field(ge=0, description="问题列表中的序号")


class EvalImportRequest(BaseModel):
    rows: list[dict] = Field(description="[{id: 记录ID, human_score: 人工评分, grader: 评分人(可选)}]")


class EvalAbRunRequest(BaseModel):
    limit: int = Field(default=20, ge=1, le=50, description="最多为多少条已人工打分的提交补跑盲评")


class FeedbackRequest(BaseModel):
    name: Optional[str] = Field(default=None, max_length=30, description="姓名(可匿待)")
    role: Optional[str] = Field(default=None, max_length=30, description="身份(本科生/研究生/教师等)")
    q1_useful: str = Field(min_length=2, max_length=500, description="哪个功能对你最有用?为什么?")
    q2_confusing: str = Field(min_length=2, max_length=500, description="哪里让你看不懂或有疑问?")
    q3_quote: str = Field(min_length=5, max_length=500, description="一句话评价(将展示在作品介绍中)")
