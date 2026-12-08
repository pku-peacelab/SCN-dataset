% close all;
% clear;
% clc;
% dbstop if error;
%%
warning off
addpath(genpath('../../Lib'));

opt=jsondecode(fileread('config.json'));
dataid = opt.factory.dataid;
describe = opt.factory.describe;
outputpath0 = [opt.factory.taskpath,'/',opt.factory.outputmethod];
errorpath = [opt.factory.taskpath,'/',opt.factory.errorpath];

%% main code
try
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
    %% NormCorre
    % generate outputpath from dataid
    for item=1:size(dataid,1)
        inputpath = []; outputpath = [];
        % 更新路径
        inputdatapath = [opt.factory.datapath,'/',dataid{item}];
        inputName = Sortnat_Name(dir([inputdatapath,'/',opt.CellVideoFolderName,'*']));
        CellVideoName = inputName;
        Channels = inputName;
        CellVideoTemplate = opt.CellVideo_Template;
        % 更新inputpath和outputpath
        if size(CellVideoName,1)==1
            Channels_template_flag = 1;
            inputpath{1,1}=[opt.factory.datapath,'/',dataid{item},'/',CellVideoName{1,1},'/',opt.collation.cellvideo];
            outputpath{1,1} = [outputpath0,'/',dataid{item},'/',CellVideoName{1,1},'/',opt.collation.processedvideo];
            if ~exist(outputpath{1,1})
                mkdir(outputpath{1,1});
            end
        else
            Channels_template_flag = zeros(size(Channels,1),1);
            for i=1:size(Channels,1)
                inputpath{i,1}=[opt.factory.datapath,'/',dataid{item},'/',CellVideoName{i,1},'/',opt.collation.cellvideo];
                outputpath{i,1} = [outputpath0,'/',dataid{item},'/',Channels{i,1},'/',opt.collation.processedvideo];
                if ~exist(outputpath{i,1})
                    mkdir(outputpath{i,1});
                end
                if strcmpi(CellVideoName{i,1},CellVideoTemplate)
                    Channels_template_flag(i,1) = 1;
                end
            end
        end
        opt.Channels_template_flag = Channels_template_flag;
        if opt.methodtype == "nointerp_multichannels"
            video_alignment_nointerp_multichannels(inputpath,outputpath,opt);
        elseif opt.methodtype == "nointerp_betweentif"
            video_alignment_nointerp_betweentif(inputpath,outputpath,opt);
        elseif opt.methodtype == "nointerp_nonrigid"
            video_alignment_nointerp_nonrigid(inputpath,outputpath,opt);
        elseif opt.methodtype == "nointerp_singlechannel"
            video_alignment_nointerp_singlechannel(inputpath,outputpath,opt);
        else
            return
        end
    end
    
    %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
catch ME
    % Wrong Infomation
    ferror = fopen(errorpath,'w');
    for e=1:length(ME.stack)
        fprintf(ferror,'%s.m at line %i\n', ME.stack(e).name, ME.stack(e).line);
    end
    fprintf(ferror,'%s\n',ME.message);
    fclose(ferror);
end