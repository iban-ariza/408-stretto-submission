from aws_cdk import (
    Stack,
    RemovalPolicy,
    CfnOutput,
    Duration,
    aws_rds as rds,
    aws_ec2 as ec2,
    aws_secretsmanager as secretsmanager,
    aws_ssm as ssm,
)
import aws_cdk as cdk
from constructs import Construct

class DatabaseStack(Stack):
    """
    Database Stack for Stretto Assessment
    
    Creates:
    - VPC with public and private subnets
    - RDS PostgreSQL 15 instance
    - Redis (ElastiCache) cluster for session state (optional)
    - Secrets Manager entry for database credentials
    - SSM Parameter for connection string
    """

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Create VPC with 2 AZs
        self.vpc = ec2.Vpc(
            self, "AppVPC",
            max_azs=2,
            nat_gateways=1,  # One NAT gateway to save costs
            subnet_configuration=[
                ec2.SubnetConfiguration(
                    name="Public",
                    subnet_type=ec2.SubnetType.PUBLIC,
                    cidr_mask=24,
                ),
                ec2.SubnetConfiguration(
                    name="Private",
                    subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS,
                    cidr_mask=24,
                ),
                ec2.SubnetConfiguration(
                    name="Isolated",
                    subnet_type=ec2.SubnetType.PRIVATE_ISOLATED,
                    cidr_mask=24,
                ),
            ],
        )

        # Security group for database
        db_security_group = ec2.SecurityGroup(
            self, "DatabaseSecurityGroup",
            vpc=self.vpc,
            description="Security group for RDS PostgreSQL",
            allow_all_outbound=True,
        )
        
        # Allow connections from within the VPC (Lambda functions will be in private subnets)
        db_security_group.add_ingress_rule(
            ec2.Peer.ipv4(self.vpc.vpc_cidr_block),
            ec2.Port.tcp(5432),
            "Allow PostgreSQL access from within VPC"
        )
        
        # Store reference to security group for potential future use
        self.db_security_group = db_security_group

        # RDS PostgreSQL 15 instance
        self.database = rds.DatabaseInstance(
            self, "PostgresDatabase",
            engine=rds.DatabaseInstanceEngine.postgres(
                version=rds.PostgresEngineVersion.VER_15
            ),
            instance_type=ec2.InstanceType.of(
                ec2.InstanceClass.T3,
                ec2.InstanceSize.MICRO  # Free tier eligible
            ),
            vpc=self.vpc,
            vpc_subnets=ec2.SubnetSelection(
                subnet_type=ec2.SubnetType.PRIVATE_ISOLATED
            ),
            security_groups=[db_security_group],
            database_name="stretto_orders",
            allocated_storage=20,  # GB
            storage_encrypted=True,
            multi_az=False,  # Set to True for production
            auto_minor_version_upgrade=True,
            backup_retention=cdk.Duration.days(7),
            deletion_protection=False,  # Set to True for production
            removal_policy=RemovalPolicy.DESTROY,  # For development only
        )

        # Store database connection string in SSM Parameter Store
        connection_string = ssm.StringParameter(
            self, "DatabaseConnectionString",
            parameter_name="/stretto-assessment/database/connection-string",
            string_value=f"postgresql://{self.database.instance_endpoint.hostname}:5432/stretto_orders",
            description="Database connection string for Stretto Assessment",
        )

        # Redis cluster for session state (optional for MVP)
        redis_security_group = ec2.SecurityGroup(
            self, "RedisSecurityGroup",
            vpc=self.vpc,
            description="Security group for Redis/ElastiCache",
            allow_all_outbound=True,
        )

        # Note: ElastiCache requires a subnet group
        # For MVP, we can skip Redis or use a simpler in-memory solution
        # Uncomment below to add ElastiCache Redis:
        """
        from aws_cdk import aws_elasticache as elasticache
        
        redis_subnet_group = elasticache.CfnSubnetGroup(
            self, "RedisSubnetGroup",
            description="Subnet group for Redis",
            subnet_ids=[subnet.subnet_id for subnet in self.vpc.private_subnets],
        )
        
        self.redis_cluster = elasticache.CfnCacheCluster(
            self, "RedisCluster",
            cache_node_type="cache.t3.micro",
            engine="redis",
            num_cache_nodes=1,
            vpc_security_group_ids=[redis_security_group.security_group_id],
            cache_subnet_group_name=redis_subnet_group.ref,
        )
        """

        # Outputs
        CfnOutput(
            self, "VPCId",
            value=self.vpc.vpc_id,
            description="VPC ID",
            export_name="StreettoAssessmentVPCId",
        )

        CfnOutput(
            self, "DatabaseEndpoint",
            value=self.database.instance_endpoint.hostname,
            description="Database endpoint",
            export_name="StreettoAssessmentDatabaseEndpoint",
        )

        CfnOutput(
            self, "DatabaseSecretArn",
            value=self.database.secret.secret_arn,
            description="Database credentials secret ARN",
            export_name="StreettoAssessmentDatabaseSecretArn",
        )

        CfnOutput(
            self, "DatabaseSecurityGroupId",
            value=db_security_group.security_group_id,
            description="Database security group ID",
            export_name="StreettoAssessmentDatabaseSecurityGroupId",
        )

