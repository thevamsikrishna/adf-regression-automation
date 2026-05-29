CREATE SCHEMA audit;
GO

CREATE TABLE audit.RegressionRun (
    RunId UNIQUEIDENTIFIER NOT NULL PRIMARY KEY,
    EnvironmentName VARCHAR(30) NOT NULL,
    GitCommitSha VARCHAR(64) NOT NULL,
    TriggeredBy VARCHAR(255) NOT NULL,
    TotalPipelines INT NOT NULL,
    TotalChecks INT NOT NULL,
    PassedChecks INT NOT NULL DEFAULT 0,
    FailedChecks INT NOT NULL DEFAULT 0,
    Status VARCHAR(30) NOT NULL,
    StartedAtUtc DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME(),
    CompletedAtUtc DATETIME2(3) NULL
);
GO

CREATE TABLE audit.PipelineRunTracker (
    PipelineRunTrackerId BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    RunId UNIQUEIDENTIFIER NOT NULL,
    AdfRunId VARCHAR(100) NOT NULL,
    PipelineName VARCHAR(255) NOT NULL,
    DatabricksRunId VARCHAR(100) NULL,
    Status VARCHAR(30) NOT NULL,
    AttemptNumber INT NOT NULL,
    StartedAtUtc DATETIME2(3) NOT NULL,
    CompletedAtUtc DATETIME2(3) NULL,
    ErrorMessage NVARCHAR(MAX) NULL,
    CONSTRAINT FK_PipelineRunTracker_RegressionRun
        FOREIGN KEY (RunId) REFERENCES audit.RegressionRun(RunId)
);
GO

CREATE TABLE audit.ValidationResult (
    ValidationResultId BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    RunId VARCHAR(100) NOT NULL,
    TestCaseId VARCHAR(100) NOT NULL,
    PipelineName VARCHAR(255) NOT NULL,
    ValidationName VARCHAR(255) NOT NULL,
    CheckType VARCHAR(50) NOT NULL,
    Status VARCHAR(30) NOT NULL,
    Severity VARCHAR(30) NOT NULL,
    DurationMs INT NOT NULL,
    DetailsJson NVARCHAR(MAX) NOT NULL,
    CreatedAtUtc DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

CREATE INDEX IX_ValidationResult_Run_Status
ON audit.ValidationResult (RunId, Status, Severity);
GO

